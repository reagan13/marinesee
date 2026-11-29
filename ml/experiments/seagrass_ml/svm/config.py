"""Phase 5 declarations: fixed v3 control, declared SVM grid, and test lock.

Phase 4 is APPROVED with no feature improvement. Every condition here uses the
approved `F0_v3_control` input: v3 features with the current `A2_current`
augmentation, so only SVM configuration varies. See D-015.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[4]

PHASE = "phase-05-svm-optimization"
OWNER = "Agent 5"
SCHEMA_VERSION = "phase5-1.0"

SEED = 42
IMAGE_SIZE = 256
FEATURE_VERSION = "v3"
FEATURE_LENGTH = 156
MAX_PER_CLASS = 400
VARIANT = "all"
AUGMENTATION_CONTROL = "A2_current"

EXPECTED_MANIFEST_SHA256 = "6c073420a9f086e56c3df2e31a9cf8262129ef821135a240f474e32360a3eba8"
EXPECTED_SPLIT_FINGERPRINT = "54502bc7fa7bac17ad75086fa685477cab1cd1489d36946451ea473f741127cf"
EXPECTED_COUNTS = {
    "train_real": 1142,
    "train_augmented": 1667,
    "val": 245,
    "test": 245,
    "augmented_copies": 525,
}

CONTROL_ID = "S0_control_rbf_C100_g0.01_none"
CONTROL_PARAMS = {"kernel": "rbf", "C": 100.0, "gamma": 0.01, "class_weight": None}
CONTROL_VAL_ACCURACY = 0.5387755102040817
CONTROL_VAL_MACRO_F1 = 0.47443749645258915

RBF_C = (0.3, 1.0, 3.0, 10.0, 30.0, 100.0, 300.0, 1000.0)
RBF_GAMMA: tuple[str | float, ...] = ("scale", 0.001, 0.003, 0.01, 0.03, 0.1)
LINEAR_C = (0.001, 0.003, 0.01, 0.03, 0.1, 0.3, 1.0, 3.0)
BALANCED_RBF_C = (10.0, 100.0)
BALANCED_RBF_GAMMA: tuple[str | float, ...] = ("scale", 0.01, 0.03)
BALANCED_LINEAR_C = (0.01, 0.1, 1.0)

SELECTION_METRIC = "validation_macro_f1"
SELECTION_TIE_BREAK = "validation accuracy, then smaller C, then declared grid order"
MATERIALITY_THRESHOLD = 0.005
MATERIALITY_DECISION = "D-008 (OPEN, provisional)"
MAX_GAP_INCREASE = 0.05

TEST_ACCESS = {
    "accessed": False,
    "decision": "locked (D-012/D-015)",
    "note": "Test rows counted from the manifest only; no test image opened, loaded, featurized, or scored.",
}

DEFAULT_MANIFEST = ROOT / "ml" / "artifacts" / "candidates" / "phase-01" / "split_manifest.json"
PHASE4_CACHE = ROOT / "ml" / "artifacts" / "candidates" / "phase-04" / "features_cache.npz"
PHASE3_A2_METRICS = (
    ROOT
    / "ml"
    / "artifacts"
    / "candidates"
    / "phase-03"
    / "conditions"
    / "A2_current"
    / "metrics.json"
)
DEFAULT_DATA_ROOT = ROOT / "assets" / "species" / "Seagrass"
DEFAULT_OUT = ROOT / "ml" / "artifacts" / "candidates" / "phase-05"
REPORT_PATH = ROOT / "reports" / "PHASE_5_SVM_OPTIMIZATION.md"
DECISION_RECORD = "D-015 (Phase 5 authorization)"


@dataclass(frozen=True)
class Candidate:
    id: str
    family: str
    changed_factor: str
    kernel: str
    C: float
    gamma: str | float | None
    class_weight: str | None
    control: bool = False
    order: int = 0

    @property
    def params(self) -> dict[str, Any]:
        return {
            "kernel": self.kernel,
            "C": self.C,
            "gamma": self.gamma,
            "class_weight": self.class_weight,
        }


def _num(value: float) -> str:
    return f"{float(value):g}"


def _gamma_tag(gamma: str | float | None) -> str:
    return "scale" if gamma == "scale" or gamma is None else _num(float(gamma))


def _id(kernel: str, C: float, gamma: str | float | None, class_weight: str | None) -> str:
    kernel_tag = "RBF" if kernel == "rbf" else "LIN"
    parts = [kernel_tag, f"C{_num(C)}"]
    if kernel == "rbf":
        parts.append(f"g{_gamma_tag(gamma)}")
    parts.append("none" if class_weight is None else class_weight)
    return "_".join(parts)


def candidates() -> list[Candidate]:
    items: list[Candidate] = [
        Candidate(
            id=CONTROL_ID,
            family="control",
            changed_factor="none (v3, A2_current control)",
            kernel="rbf",
            C=float(CONTROL_PARAMS["C"]),
            gamma=float(CONTROL_PARAMS["gamma"]),
            class_weight=CONTROL_PARAMS["class_weight"],
            control=True,
            order=0,
        )
    ]
    for C in RBF_C:
        for gamma in RBF_GAMMA:
            if C == CONTROL_PARAMS["C"] and gamma == CONTROL_PARAMS["gamma"]:
                continue
            items.append(
                Candidate(
                    id=_id("rbf", C, gamma, None),
                    family="rbf_grid",
                    changed_factor=f"RBF C={_num(C)}, gamma={_gamma_tag(gamma)}, class_weight=None",
                    kernel="rbf",
                    C=float(C),
                    gamma=gamma,
                    class_weight=None,
                    order=len(items),
                )
            )
    for C in LINEAR_C:
        items.append(
            Candidate(
                id=_id("linear", C, None, None),
                family="linear_grid",
                changed_factor=f"linear kernel C={_num(C)}, class_weight=None",
                kernel="linear",
                C=float(C),
                gamma=None,
                class_weight=None,
                order=len(items),
            )
        )
    for C in BALANCED_RBF_C:
        for gamma in BALANCED_RBF_GAMMA:
            items.append(
                Candidate(
                    id=_id("rbf", C, gamma, "balanced"),
                    family="class_weight_interaction",
                    changed_factor=f"RBF C={_num(C)}, gamma={_gamma_tag(gamma)}, class_weight=balanced",
                    kernel="rbf",
                    C=float(C),
                    gamma=gamma,
                    class_weight="balanced",
                    order=len(items),
                )
            )
    for C in BALANCED_LINEAR_C:
        items.append(
            Candidate(
                id=_id("linear", C, None, "balanced"),
                family="class_weight_interaction",
                changed_factor=f"linear kernel C={_num(C)}, class_weight=balanced",
                kernel="linear",
                C=float(C),
                gamma=None,
                class_weight="balanced",
                order=len(items),
            )
        )
    return items


CANDIDATES: tuple[Candidate, ...] = tuple(candidates())
CANDIDATE_IDS: tuple[str, ...] = tuple(item.id for item in CANDIDATES)


def candidate(candidate_id: str) -> Candidate:
    for item in CANDIDATES:
        if item.id == candidate_id:
            return item
    raise KeyError(candidate_id)


def search_space_document() -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "phase": PHASE,
        "owner": OWNER,
        "feature_version": FEATURE_VERSION,
        "feature_length": FEATURE_LENGTH,
        "augmentation_control": AUGMENTATION_CONTROL,
        "seed": SEED,
        "control": {
            "candidate_id": CONTROL_ID,
            "params": {**CONTROL_PARAMS, "probability": False},
            "expected_validation_accuracy": CONTROL_VAL_ACCURACY,
            "expected_validation_macro_f1": CONTROL_VAL_MACRO_F1,
        },
        "rbf_grid": {
            "C": list(RBF_C),
            "gamma": list(RBF_GAMMA),
            "class_weight": None,
        },
        "linear_grid": {"C": list(LINEAR_C), "gamma": None, "class_weight": None},
        "class_weight_conditions": {
            "rbf": {
                "C": list(BALANCED_RBF_C),
                "gamma": list(BALANCED_RBF_GAMMA),
                "class_weight": "balanced",
            },
            "linear": {"C": list(BALANCED_LINEAR_C), "gamma": None, "class_weight": "balanced"},
        },
        "additional_kernels": [],
        "selection": {
            "metric": SELECTION_METRIC,
            "tie_break": SELECTION_TIE_BREAK,
            "search_probability": False,
            "winner_refit_probability": True,
            "threshold_fit": "validation probabilities; shared choose_retake_threshold rule",
        },
        "materiality": {
            "absolute_macro_f1_threshold": MATERIALITY_THRESHOLD,
            "decision": MATERIALITY_DECISION,
            "max_gap_increase": MAX_GAP_INCREASE,
        },
        "test_access": dict(TEST_ACCESS),
        "candidate_count": len(CANDIDATES),
        "candidates": [asdict(item) for item in CANDIDATES],
    }
