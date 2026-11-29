"""Run development and test in distinct stages with separate photo access."""

from .modeling import dataset, extract_row, fit, metrics, training_quality, tune
from .package import LOCK, PARITY, freeze, load_bundle, verify_parity
from .records import read_record, sha256, write_record
from .split import FOLD_COUNT, STUDY_SPECIES, evaluation_rows, training_rows


def train(root, split, bundle):
    bundle.mkdir(parents=True, exist_ok=False)
    development = training_rows(split["rows"])
    vectors = {row["path"]: extract_row(root, row) for row in development}
    config, trials, stop = tune(development, vectors)
    write_record(bundle / "split_verification.json", {k: v for k, v in split.items() if k != "rows"})
    write_record(bundle / "trials.json", {
        "trials": trials, "stop_reason": stop, "selected_config": config,
        "split_sha256": split["split_sha256"], "final_training_quality": training_quality(development),
        "development_photos": len(development), "development_groups": len({r["group_id"] for r in development}),
        "fold_training_quality": {str(fold): training_quality(training_rows(development, fold))
                                  for fold in range(FOLD_COUNT)},
        "new_test_photos_loaded": 0, "historical_test_photos_loaded": 0,
    })
    model = fit(config, dataset(development, vectors))
    freeze(bundle, model, config, split["split_sha256"])
    verify_parity(bundle, model, root, development, vectors)


def evaluate(root, split, bundle):
    model, lock = load_bundle(bundle)
    if lock.get("evaluation_scope") == "development_only":
        raise ValueError("This development-only candidate requires a fresh, independently cleared test")
    lock_hash = sha256((bundle / LOCK).read_bytes())
    parity = read_record(bundle / PARITY)
    if (lock["split_sha256"] != split["split_sha256"] or parity["lock_sha256"] != lock_hash
            or not parity["passed"]
            or sha256((bundle / "trials.json").read_bytes()) != lock["trials_sha256"]):
        raise ValueError("Prototype is not locked and parity-verified for this split")
    test = evaluation_rows(split["rows"], "test")
    if len({row["label"] for row in test}) < 2:
        return {"status": "insufficient_group_support", "new_test_photos_loaded": 0}

    write_record(bundle / "test_access.json", {
        "attempt": 1, "lock_sha256": lock_hash, "split_sha256": split["split_sha256"],
        "selected_originals": len(test),
    })
    vectors = {row["path"]: extract_row(root, row) for row in test}
    xy = dataset(test, vectors)
    report = metrics(model, xy)
    for label, score in report["per_species"].items():
        score["groups"] = len({row["group_id"] for row in test if row["label"] == label})
        score["status"] = "exploratory" if score["groups"] else "unevaluated"
    report.update({
        "status": "exploratory",
        "new_test_photos_loaded": len(test),
        "historical_test_photos_loaded": 0,
        "lock_sha256": lock_hash,
        "validation_only_species": [label for label in STUDY_SPECIES
                                    if split["support"][label]["validation_0"]["groups"]
                                    and not report["per_species"][label]["groups"]],
        "predictions": [{"group_id": row["group_id"], "actual": row["label"], "predicted": pred}
                        for row, pred in zip(test, model.predict(xy[0]))],
    })
    write_record(bundle / "test_metrics.json", report)
    return report
