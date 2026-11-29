"""Run or resume Phase 4 locally with terminal progress."""

import argparse
from pathlib import Path
from time import perf_counter

from phase4_inputs import FEATURE_COUNT, LABELS, load_features
from phase4_runner import CANDIDATES, GRID, Phase4Run


WORKSPACE = Path(__file__).resolve().parent.parent
DEFAULT_FEATURE_FILE = WORKSPACE / "data/processed/phase-3/crop-features.jsonl"
DEFAULT_OUTPUT_DIR = WORKSPACE / "data/processed/phase-4"


def open_run(feature_file, output_dir):
    print("Checking feature vectors, split coverage, training hold, and crop provenance…", flush=True)
    features = load_features(
        feature_file,
        WORKSPACE / "data/phase-2/split.json",
        WORKSPACE / "data/phase-3/training-holds.json",
    )
    print(f"Passed: {FEATURE_COUNT} finite features per row across {len(LABELS)} species")
    for key, count in features.counts.items():
        print(f"  {key.replace('_', ' ').capitalize()}: {count:,}")
    for key, digest in features.input_hashes.items():
        print(f"  {key.replace('_', ' ').capitalize()} SHA-256: {digest}")
    return Phase4Run(output_dir, features)


def terminal_progress(total=len(CANDIDATES)):
    started = perf_counter()

    def progress(event, completed, candidate, elapsed, record):
        filled = round(24 * completed / total)
        bar = "#" * filled + "-" * (24 - filled)
        details = ""
        if candidate is not None:
            name, index = candidate
            settings = GRID[index]
            details = (f" | {name} [{index:02d}] {settings['kernel']} C={settings['C']}"
                       f" gamma={settings['gamma']} weight={settings['class_weight']}"
                       f" | fit and scoring {elapsed:.1f}s")
        print(f"[{bar}] {completed}/{total} {event} | session {perf_counter() - started:.0f}s"
              f"{details}", flush=True)
        if record is not None:
            print("  " + " | ".join(
                f"{split} accuracy {record[split]['accuracy']:.2%}, "
                f"macro F1 {record[split]['macro_f1']:.4f}"
                for split in ("training", "validation")
            ), flush=True)

    return progress


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--feature-file", type=Path, default=DEFAULT_FEATURE_FILE)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--smoke-only", action="store_true")
    parser.add_argument("--rbf-first", action="store_true",
                        help="Run outstanding RBF candidates before outstanding linear candidates.")
    args = parser.parse_args()
    run = open_run(args.feature_file, args.output_dir)
    if args.rbf_first and not args.smoke_only:
        print("Scheduling the remaining RBF fits before the linear fits.", flush=True)
    run.run(terminal_progress(), smoke_only=args.smoke_only, heartbeat_seconds=10,
            rbf_first=args.rbf_first)
    if not args.smoke_only:
        winner = run.finalize()
        scores = winner["validation"]
        print(f"Winner: {winner['training_set']} grid index {winner['grid_index']} | "
              f"validation accuracy {scores['accuracy']:.2%} | macro F1 {scores['macro_f1']:.4f}")
        print(f"Verified model and comparison saved to {run.output.resolve()}")


if __name__ == "__main__":
    main()
