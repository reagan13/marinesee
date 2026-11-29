"""Build the split, train the prototype, run its test or predict local images."""

import argparse
import json
from pathlib import Path

from .records import read_record, write_record
from .split import HISTORICAL_PATH, REVIEW_PATH, build_split


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    for mode in ("split", "train", "evaluate"):
        stage = modes.add_parser(mode)
        stage.add_argument("--root", type=Path, default=Path.cwd(),
                           help="Root containing the review manifest, historical metadata and originals")
        stage.add_argument("--split", type=Path, required=True, help="Verified split JSON path")
        if mode != "split":
            stage.add_argument("--bundle", type=Path, required=True)
    inference = modes.add_parser("predict")
    inference.add_argument("--bundle", type=Path, required=True)
    inference.add_argument("images", type=Path, nargs="+")
    args = parser.parse_args()
    if args.mode == "predict":
        from .package import predict

        print(json.dumps(predict(args.bundle, args.images), indent=2))
        return

    root = args.root.resolve()
    split = build_split(root / REVIEW_PATH, root / HISTORICAL_PATH)
    if args.mode == "split":
        write_record(args.split, split)
        print(split["split_sha256"])
        return
    if read_record(args.split) != split:
        raise ValueError("Saved split differs from the verified fixed allocation")

    from .run import evaluate, train

    if args.mode == "train":
        train(root, split, args.bundle.resolve())
        print(args.bundle)
    else:
        print(json.dumps(evaluate(root, split, args.bundle), indent=2))


if __name__ == "__main__":
    main()
