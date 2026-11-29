"""Test group weighting and stronger regularization on the cleared development folds."""

import argparse
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

import numpy as np

from .modeling import BASELINE, dataset, extract_row, fit, fold_metrics, validation_support
from .package import LOCK, freeze, verify_parity
from .records import read_record, sha256, write_record
from .split import FOLD_COUNT, HISTORICAL_PATH, REVIEW_PATH, build_split, evaluation_rows, training_rows


def group_weights(rows):
    """Give each capture an equal contribution within its species and soften class skew."""
    group_sizes = Counter(row["group_id"] for row in rows)
    species_groups = defaultdict(set)
    for row in rows:
        species_groups[row["label"]].add(row["group_id"])
    weights = np.array([1 / (group_sizes[row["group_id"]] * len(species_groups[row["label"]]) ** 0.5)
                        for row in rows])
    return weights / weights.mean()


def compare(trials, folds, sample_weights):
    incumbent = {"svm": BASELINE, "sample_weight": None}
    incumbent_scores = None
    rejected = 0
    stop = "planned_changes_exhausted"
    for change in ("baseline", "group_weights", "lower_c", "lower_gamma"):
        if change == "group_weights":
            config = incumbent | {"sample_weight": "inverse_group_size_and_sqrt_inverse_class_groups"}
        elif change == "lower_c":
            config = incumbent | {"svm": incumbent["svm"] | {"C": 1 / 3}}
        elif change == "lower_gamma":
            config = incumbent | {"svm": incumbent["svm"] | {"gamma": 0.003}}
        else:
            config = incumbent
        weights = sample_weights if config["sample_weight"] else None
        result = fold_metrics(config["svm"], folds, sample_weights=weights)
        scores = [fold["validation"]["macro_f1"] for fold in result]
        improved = (sum(new > old for old, new in zip(incumbent_scores, scores))
                    if incumbent_scores is not None else None)
        accepted = improved is None or (median(scores) > median(incumbent_scores) and improved > len(folds) / 2)
        trials.append({"change": change, "config": config, "folds": result, "accepted": accepted,
                       "median_validation_macro_f1": median(scores), "folds_improved": improved})
        if accepted:
            incumbent, incumbent_scores = config, scores
            rejected = 0
        else:
            rejected += 1
        if rejected == 2:
            stop = "two_consecutive_rejections"
            break
    return incumbent, stop


def run(root, split, reference, output):
    reference_bytes = (reference / LOCK).read_bytes()
    frozen = read_record(reference / LOCK)
    if frozen["split_sha256"] != split["split_sha256"] or frozen["svm"] != BASELINE:
        raise ValueError("Reference must be the frozen unweighted baseline on the verified split")
    development = training_rows(split["rows"])
    validation = [evaluation_rows(development, f"validation_{fold}") for fold in range(FOLD_COUNT)]
    if not validation_support(validation):
        raise ValueError("Insufficient cleared grouped validation support")
    output.mkdir(parents=True, exist_ok=False)
    vectors = {row["path"]: extract_row(root, row) for row in development}
    training = [training_rows(development, fold) for fold in range(FOLD_COUNT)]
    folds = [(dataset(train, vectors), dataset(val, vectors)) for train, val in zip(training, validation)]
    trials = []
    config, stop = compare(trials, folds, [group_weights(rows) for rows in training])
    promoted = sum(trial["accepted"] for trial in trials) > 1
    write_record(output / "trials.json", {
        "reference_lock_sha256": sha256(reference_bytes), "split_sha256": split["split_sha256"],
        "evaluation_scope": "development_only", "historical_test_photos_loaded": 0,
        "new_test_photos_loaded": 0, "trials": trials, "stop_reason": stop,
        "candidate_packaged": promoted, "selected_config": config,
    })
    if promoted:
        weights = group_weights(development) if config["sample_weight"] else None
        model = fit(config["svm"], dataset(development, vectors), sample_weight=weights)
        freeze(output, model, config["svm"], split["split_sha256"], development_only=True)
        verify_parity(output, model, root, development, vectors)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--split", type=Path, required=True)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    root = args.root.resolve()
    split = build_split(root / REVIEW_PATH, root / HISTORICAL_PATH)
    if read_record(args.split) != split:
        raise ValueError("Saved split differs from the verified fixed allocation")
    run(root, split, args.reference, args.out.resolve())


if __name__ == "__main__":
    main()
