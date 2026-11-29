"""Phase 6 declarations: approved winners, selection rule, and the test lock."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[4]

PHASE = "phase-06-evaluation"
OWNER = "Agent 6"
SCHEMA_VERSION = "phase6-1.0"

SEED = 42
IMAGE_SIZE = 256
FEATURE_VERSION = "v3"
FEATURE_LENGTH = 156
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
EXPECTED_LABELS = (
    "cymodocea_rotundata",
    "cymodocea_serrulata",
    "enhalus_acoroides",
    "halodule_pinifolia",
    "halodule_uninervis",
    "halophila_minor",
    "halophila_ovalis",
    "syringodium_isoetifolium",
)

DEFAULT_MANIFEST = ROOT / "ml" / "artifacts" / "candidates" / "phase-01" / "split_manifest.json"
PHASE4_CACHE = ROOT / "ml" / "artifacts" / "candidates" / "phase-04" / "features_cache.npz"
DEFAULT_OUT = ROOT / "ml" / "artifacts" / "candidates" / "phase-06"
REPORT_PATH = ROOT / "reports" / "PHASE_6_SELECTION.md"
DECISION_RECORD = "D-016 (Phase 6 validation authorization)"

CONTROL_ID = "P5-S0_control_rbf_C100_g0.01_none"
CONTROL_PARAMS = {"kernel": "rbf", "C": 100.0, "gamma": 0.01, "class_weight": None}
CONTROL_VAL_ACCURACY = 0.5387755102040817
CONTROL_VAL_MACRO_F1 = 0.47443749645258915
MATERIALITY_THRESHOLD = 0.005
MATERIALITY_DECISION = "D-008 (OPEN, provisional)"

SELECTION_METRIC = "validation_macro_f1"
SELECTION_TIE_BREAK = (
    "validation accuracy, then fewer changed factors, then probability-enabled "
    "artifact for thresholding, then later declared phase order"
)

TEST_ACCESS = {
    "accessed": False,
    "decision": "locked (D-012/D-016)",
    "note": "Test rows counted from the manifest only; no test image opened, loaded, featurized, or scored.",
}


@dataclass(frozen=True)
class ApprovedCandidate:
    id: str
    phase: str
    condition_id: str
    record_path: Path
    model_path: Path
    artifact_dir: Path
    feature_version: str
    changed_factors: int
    has_probability: bool
    order: int


def _candidate(
    *,
    id: str,
    phase: str,
    condition_id: str,
    phase_dir: str,
    feature_version: str,
    changed_factors: int,
    has_probability: bool,
    order: int,
    model_path: Path | None = None,
) -> ApprovedCandidate:
    base = ROOT / "ml" / "artifacts" / "candidates" / phase_dir / "conditions" / condition_id
    artifact_dir = base
    if phase_dir == "phase-05":
        artifact_dir = base.parents[1] / "winner"
    return ApprovedCandidate(
        id=id,
        phase=phase,
        condition_id=condition_id,
        record_path=base / "run_record.json",
        model_path=model_path or (artifact_dir / "model.joblib"),
        artifact_dir=artifact_dir,
        feature_version=feature_version,
        changed_factors=changed_factors,
        has_probability=has_probability,
        order=order,
    )


CANDIDATES: tuple[ApprovedCandidate, ...] = (
    _candidate(
        id="P2-C1_control_none",
        phase="phase-02-imbalance",
        condition_id="C1_control_none",
        phase_dir="phase-02",
        feature_version="v3",
        changed_factors=0,
        has_probability=False,
        order=2,
    ),
    _candidate(
        id="P3-A2_current",
        phase="phase-03-augmentation",
        condition_id="A2_current",
        phase_dir="phase-03",
        feature_version="v3",
        changed_factors=0,
        has_probability=False,
        order=3,
    ),
    _candidate(
        id="P4-F0_v3_control",
        phase="phase-04-feature-engineering",
        condition_id="F0_v3_control",
        phase_dir="phase-04",
        feature_version="F0_v3_control",
        changed_factors=0,
        has_probability=False,
        order=4,
    ),
    _candidate(
        id=CONTROL_ID,
        phase="phase-05-svm-optimization",
        condition_id="S0_control_rbf_C100_g0.01_none",
        phase_dir="phase-05",
        feature_version="v3",
        changed_factors=0,
        has_probability=True,
        order=5,
    ),
)
CANDIDATE_IDS: tuple[str, ...] = tuple(item.id for item in CANDIDATES)


def candidate(candidate_id: str) -> ApprovedCandidate:
    for item in CANDIDATES:
        if item.id == candidate_id:
            return item
    raise KeyError(candidate_id)


def comparison_document() -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "phase": PHASE,
        "owner": OWNER,
        "feature_version": FEATURE_VERSION,
        "feature_length": FEATURE_LENGTH,
        "augmentation_control": AUGMENTATION_CONTROL,
        "seed": SEED,
        "manifest_sha256": EXPECTED_MANIFEST_SHA256,
        "split_fingerprint": EXPECTED_SPLIT_FINGERPRINT,
        "selection_metric": SELECTION_METRIC,
        "selection_tie_break": SELECTION_TIE_BREAK,
        "materiality_threshold": MATERIALITY_THRESHOLD,
        "materiality_decision": MATERIALITY_DECISION,
        "decision_record": DECISION_RECORD,
        "test_access": TEST_ACCESS,
        "candidates": [
            {
                "id": item.id,
                "phase": item.phase,
                "condition_id": item.condition_id,
                "record_path": str(item.record_path),
                "model_path": str(item.model_path),
                "artifact_dir": str(item.artifact_dir),
                "feature_version": item.feature_version,
                "changed_factors": item.changed_factors,
                "has_probability": item.has_probability,
                "order": item.order,
            }
            for item in CANDIDATES
        ],
    }
