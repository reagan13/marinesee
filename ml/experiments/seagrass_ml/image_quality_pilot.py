"""Compare automatic cropping and training-image screening on historic development data."""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.ndimage import laplace
from scipy.stats import rankdata
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import StratifiedGroupKFold

from ml.experiments.seagrass_ml.svm.config import CONTROL_PARAMS, SEED
from ml.src.features import extract_vector
from ml.src.leaf_focus import analyze_and_crop, for_analysis
from ml.src.preprocess import PREPARE_MAX_SIDE, _load_capped_rgb, resize_rgb
from ml.src.train_svm import make_pipeline


def observation(row):
    return Path(row["rel_path"]).stem.split("_")[0]


def development_rows(manifest, near_duplicates):
    protected = {observation(row) for row in manifest if row["split"] == "test"}
    flagged = {
        observation(row)
        for group in near_duplicates
        for row in group["items"]
    }
    return [
        row for row in manifest
        if row["decision"] == "selected" and row["split"] in {"train", "val"}
        and observation(row) not in protected | flagged
    ]


def extract(root, rows):
    """Extract both feature variants and score quality on the original frame."""
    full, cropped, quality = [], [], []
    crop_count = 0
    for row in rows:
        rgb, _ = _load_capped_rgb(root / row["rel_path"], PREPARE_MAX_SIDE)
        plant_crop, plant_share, sky_share, did_crop = analyze_and_crop(rgb)
        full_vector = extract_vector(resize_rgb(rgb), "v3")
        full.append(full_vector)
        changed = plant_crop.shape != rgb.shape
        cropped.append(extract_vector(resize_rgb(plant_crop), "v3") if changed else full_vector)
        crop_count += int(did_crop and changed)
        preview, _, _ = for_analysis(rgb)
        gray = preview @ np.array([0.299, 0.587, 0.114])
        quality.append((plant_share * (1 - sky_share), laplace(gray).var()))
    return np.asarray(full), np.asarray(cropped), np.asarray(quality), crop_count


def evaluate(x, y, fit, train, val, labels):
    """Score all models on identical train and validation rows within each fold."""
    model = make_pipeline(SEED, probability=False, **CONTROL_PARAMS)
    model.fit(x[fit], y[fit])
    train_pred, val_pred = model.predict(x[train]), model.predict(x[val])
    train_f1 = f1_score(y[train], train_pred, labels=labels, average="macro", zero_division=0)
    per_class = f1_score(y[val], val_pred, labels=labels, average=None, zero_division=0)
    val_f1 = per_class.mean()
    return {
        "fit_n": len(fit),
        "train_macro_f1": train_f1,
        "val_macro_f1": val_f1,
        "val_accuracy": accuracy_score(y[val], val_pred),
        "gap": train_f1 - val_f1,
        "val_f1_by_class": dict(zip(labels, per_class.tolist())),
    }


def screening_sets(train, y, quality, labels, rng):
    """Drop the lowest fifth per class and match removal counts in random controls."""
    screened = []
    random_controls = [[] for _ in range(10)]
    removed = {}
    for label in labels:
        candidates = train[y[train] == label]
        count = len(candidates) // 5
        ranks = rankdata(quality[candidates], axis=0).mean(axis=1)
        screened.extend(candidates[np.argsort(ranks, kind="stable")[count:]])
        removed[label] = count
        for control in random_controls:
            control.extend(rng.choice(candidates, len(candidates) - count, replace=False))
    return np.sort(screened), [np.sort(control) for control in random_controls], removed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    phase = Path("ml/artifacts/candidates/phase-01")
    manifest = json.loads((phase / "split_manifest.json").read_text(encoding="utf-8"))
    audit = json.loads((phase / "near_duplicate_audit_thr8.json").read_text(encoding="utf-8"))
    rows = development_rows(manifest["files"], audit["groups"])
    groups = np.asarray([observation(row) for row in rows])
    y = np.asarray([row["label_slug"] for row in rows])
    labels = np.unique(y).tolist()
    assert labels == sorted(manifest["species"])
    assert len({row["file_sha256"] for row in rows}) == len(rows)
    folds = list(StratifiedGroupKFold(3, shuffle=True, random_state=SEED).split(y, y, groups))
    full, cropped, quality, crop_count = extract(Path("assets/species/Seagrass"), rows)
    results = []
    for i, (train, val) in enumerate(folds):
        assert not set(groups[train]) & set(groups[val])
        assert set(y[train]) == set(y[val]) == set(labels)
        screened, controls, removed = screening_sets(
            train, y, quality, labels, np.random.default_rng(SEED + i)
        )
        results.append({
            "train_n": len(train),
            "val_n": len(val),
            "val_support": {label: int(np.sum(y[val] == label)) for label in labels},
            "removed_by_class": removed,
            "full_frame": evaluate(full, y, train, train, val, labels),
            "automatic_crop": evaluate(cropped, y, train, train, val, labels),
            "quality_screened": evaluate(cropped, y, screened, train, val, labels),
            "random_thinning": [
                evaluate(cropped, y, control, train, val, labels) for control in controls
            ],
        })
        print(f"Completed fold {i + 1}", flush=True)
    result = {
        "scope": "exploratory eight-species historical development data; no augmentation",
        "manifest_sha256": manifest["manifest_sha256"],
        "seed": SEED,
        "svm": CONTROL_PARAMS,
        "images": len(rows),
        "observation_groups": len(set(groups)),
        "images_changed_by_crop": crop_count,
        "folds": results,
    }
    with args.out.open("x", encoding="utf-8") as output:
        json.dump(result, output, indent=2)
        output.write("\n")


if __name__ == "__main__":
    main()
