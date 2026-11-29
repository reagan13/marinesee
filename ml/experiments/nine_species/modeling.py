"""Fold-local SVM training and diagnostics for paired trial comparisons."""

from collections import Counter
from statistics import median

import numpy as np
from sklearn.metrics import accuracy_score, f1_score, hinge_loss, recall_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

from .features import extract_features
from .records import sha256
from .split import FOLD_COUNT, STUDY_SPECIES, evaluation_rows, training_rows

LABELS = tuple(sorted(STUDY_SPECIES))
BASELINE = {"kernel": "rbf", "C": 1.0, "gamma": "scale", "class_weight": None}
MAX_TRIALS = 6
MAX_REJECTIONS = 2


def extract_row(root, row):
    path = (root / row["path"]).resolve()
    if not path.is_relative_to(root):
        raise ValueError(f"Photo path escapes input root: {row['path']}")
    data = path.read_bytes()
    if sha256(data) != row["image_sha256"]:
        raise ValueError(f"Photo digest mismatch: {row['path']}")
    return extract_features(data)


def dataset(rows, features):
    return np.stack([features[row["path"]] for row in rows]), np.array([row["label"] for row in rows])


def fit(config, xy, *, sample_weight=None):
    params = config.copy()
    if params["class_weight"] == "sqrt_balanced":
        counts = Counter(xy[1])
        mean_count = len(xy[1]) / len(counts)
        params["class_weight"] = {str(label): (mean_count / count) ** 0.5 for label, count in counts.items()}
    model = make_pipeline(StandardScaler(), SVC(**params, decision_function_shape="ovr",
                                                 break_ties=True, probability=False))
    fit_params = {"svc__sample_weight": sample_weight} if sample_weight is not None else {}
    model.fit(*xy, **fit_params)
    if tuple(model.classes_) != LABELS:
        raise ValueError("The fitted model must predict all nine study labels")
    return model


def metrics(model, xy):
    x, y = xy
    predicted = model.predict(x)
    present = sorted(set(y))
    recall = dict(zip(present, recall_score(y, predicted, labels=present, average=None)))
    return {
        "accuracy": float(accuracy_score(y, predicted)),
        "macro_f1": float(f1_score(y, predicted, labels=present, average="macro", zero_division=0)),
        "hinge_loss": float(hinge_loss(y, model.decision_function(x), labels=model.classes_)),
        "per_species": {label: {"photos": int(np.sum(y == label)),
                                "recall": float(recall[label]) if label in recall else None}
                        for label in LABELS},
    }


def compare_training_support(train, validation):
    x, y = train
    eligible = np.isin(y, validation[1])
    return x[eligible], y[eligible]


def fold_metrics(config, folds, *, sample_weights=None):
    results = []
    for fold, (train, validation) in enumerate(folds):
        weights = sample_weights[fold] if sample_weights is not None else None
        model = fit(config, train, sample_weight=weights)
        results.append({
            "fold": fold,
            "training": metrics(model, train),
            "training_on_validation_species": metrics(model, compare_training_support(train, validation)),
            "validation": metrics(model, validation),
        })
    return results


def fit_signal(folds):
    signals = set()
    for fold in folds:
        train = fold["training_on_validation_species"]
        val = fold["validation"]
        species = sorted((item for item in fold["training"]["per_species"].values() if item["photos"]),
                         key=lambda item: item["photos"], reverse=True)
        common = species[:2]
        other = species[2:]
        if (other and sum(item["photos"] for item in common) / sum(item["photos"] for item in species) >= 0.55
                and median(item["recall"] for item in common) - median(item["recall"] for item in other) >= 0.30
                and val["hinge_loss"] > train["hinge_loss"]):
            signals.add("class_imbalance")
        elif (train["macro_f1"] >= 0.70 and train["macro_f1"] - val["macro_f1"] >= 0.20
                and val["hinge_loss"] > train["hinge_loss"]):
            signals.add("overfit")
        elif (train["macro_f1"] < 0.65 and val["macro_f1"] < 0.65
              and abs(train["macro_f1"] - val["macro_f1"]) <= 0.15
              and train["hinge_loss"] >= 0.5):
            signals.add("underfit")
        else:
            signals.add("inconclusive")
    return next(iter(signals)) if len(signals) == 1 else "inconclusive"


def validation_support(validation_rows):
    group_sets = [{row["group_id"] for row in rows} for rows in validation_rows]
    label_sets = [{row["label"] for row in rows} for rows in validation_rows]
    return (len(label_sets[0]) >= 2 and all(labels == label_sets[0] for labels in label_sets)
            and len(set.union(*group_sets)) == sum(map(len, group_sets)))


def tune(rows, features):
    originals = [evaluation_rows(rows, f"validation_{fold}") for fold in range(FOLD_COUNT)]
    if not validation_support(originals):
        return BASELINE, [], "insufficient_group_support"
    folds = [(dataset(training_rows(rows, fold), features), dataset(val, features))
             for fold, val in enumerate(originals)]
    trials = []
    scores = []
    rejected = 0
    incumbent = BASELINE
    config = BASELINE
    stop = "trial_limit"
    while len(trials) < MAX_TRIALS:
        results = fold_metrics(config, folds)
        candidate = [fold["validation"]["macro_f1"] for fold in results]
        improved = sum(new > old for new, old in zip(candidate, scores))
        accepted = not trials or (median(candidate) > median(scores) and improved > len(folds) / 2)
        signal = fit_signal(results)
        trials.append({
            "trial": len(trials) + 1, "config": config, "folds": results,
            "median_validation_macro_f1": median(candidate),
            "folds_improved_vs_incumbent": improved if scores else None,
            "accepted": accepted, "fit_signal": signal,
        })
        if accepted:
            incumbent, scores, incumbent_signal = config, candidate, signal
            rejected = 0
        else:
            rejected += 1
        if rejected >= MAX_REJECTIONS:
            stop = "two_consecutive_rejections"
            break
        if incumbent_signal == "inconclusive":
            stop = "no_consistent_fit_signal"
            break
        tried = [trial["config"] for trial in trials]
        if incumbent_signal == "class_imbalance":
            candidates = [incumbent | {"class_weight": weight} for weight in ("balanced", "sqrt_balanced")]
        else:
            candidates = [incumbent | {"C": incumbent["C"] * (step if incumbent_signal == "underfit" else 1 / step)}
                          for step in (3, 10, 30, 100, 300, 1000)]
        config = next((candidate for candidate in candidates if candidate not in tried), None)
        if config is None:
            stop = "no_untried_diagnostic_change"
            break
    return incumbent, trials, stop


def training_quality(rows):
    counts = Counter((row["label"], row["quality"]) for row in rows)
    return {label: {quality: counts[label, quality] for quality in ("cleared", "weak_source_label")}
            for label in LABELS}
