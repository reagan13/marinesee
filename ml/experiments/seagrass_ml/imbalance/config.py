"""Phase 2 declarations: fixed inputs, conditions, and promotion rule.

One primary factor per condition; the SVM configuration and frozen split are
identical everywhere. See phases/phase-02-imbalance/SPEC.md and D-011/D-012.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]

PHASE = "phase-02-imbalance"
OWNER = "Agent 2"
SCHEMA_VERSION = "phase2-1.0"

SEED = 42
FEATURE_VERSION = "v3"
FEATURE_LENGTH = 156
IMAGE_SIZE = 256
MAX_PER_CLASS = 400
VARIANT = "all"

# Frozen Phase 1 inputs (read-only).
EXPECTED_MANIFEST_SHA256 = "6c073420a9f086e56c3df2e31a9cf8262129ef821135a240f474e32360a3eba8"
EXPECTED_SPLIT_FINGERPRINT = "54502bc7fa7bac17ad75086fa685477cab1cd1489d36946451ea473f741127cf"
EXPECTED_COUNTS = {
    "train_real": 1142,
    "val": 245,
    "test": 245,
    "train_base_augmented": 1667,
}
PHASE1_REFERENCE_ACCURACY = 0.5387755102040817
PHASE1_REFERENCE_MACRO_F1 = 0.47443749645258915

# Fixed SVM configuration. `probability=False` everywhere (no predict_proba).
BEST_PARAMS = {"kernel": "rbf", "C": 100.0, "gamma": 0.01}
RANDOM_STATE = SEED
PROBABILITY = False

# Promotion rule: D-008 (OPEN, proposed default). +0.005 absolute val macro F1.
MATERIALITY_THRESHOLD = 0.005
MATERIALITY_DECISION = "D-008 (OPEN, proposed default)"

# Imbalance study.
SAMPLING_TARGET_PER_CLASS = 200
TARGETED_PER_CLASS = 300
MAX_EXTRA_COPIES_PER_PHOTO = 3
# Classes with Phase 1 validation F1 < 0.50 (halophila_minor is exactly 0.50).
TARGETED_CLASSES: tuple[str, ...] = (
    "cymodocea_rotundata",
    "cymodocea_serrulata",
    "halodule_pinifolia",
    "halodule_uninervis",
)

CONTROL_ID = "C1_control_none"

TEST_ACCESS = {
    "accessed": False,
    "decision": "locked (D-011/D-012)",
    "note": "Test rows counted from the manifest only; no test image opened, loaded, featurized, or scored.",
}


@dataclass(frozen=True)
class Condition:
    id: str
    kind: str
    changed_factor: str
    description: str


CONDITIONS: tuple[Condition, ...] = (
    Condition(
        id="C1_control_none",
        kind="none",
        changed_factor="none (control: base augmentation, class_weight=None)",
        description="Base augmented train set; class_weight=None.",
    ),
    Condition(
        id="C2_balanced",
        kind="balanced",
        changed_factor='class_weight="balanced" (Phase 1 reference)',
        description="Base augmented train set; class_weight='balanced'.",
    ),
    Condition(
        id="C3_weight_sqrt",
        kind="sqrt_weights",
        changed_factor="class weights w_c = N/(K*sqrt(n_c)) normalized to mean 1.0",
        description="Base augmented train set; custom sqrt class weights.",
    ),
    Condition(
        id="C4_sampling",
        kind="sampling",
        changed_factor="train-only deterministic resampling to 200 per class",
        description="Base augmented train set resampled to exactly 200/class; no new images.",
    ),
    Condition(
        id="C5_targeted_aug",
        kind="targeted_aug",
        changed_factor="targeted train-only augmentation to 300 items for weak classes",
        description="Base augmented set plus real-derived copies for Phase 1 val F1 < 0.50 classes.",
    ),
)

CONDITION_IDS: tuple[str, ...] = tuple(c.id for c in CONDITIONS)


def condition(condition_id: str) -> Condition:
    for item in CONDITIONS:
        if item.id == condition_id:
            return item
    raise KeyError(condition_id)


DEFAULT_DATA_ROOT = ROOT / "assets" / "species" / "Seagrass"
DEFAULT_MANIFEST = ROOT / "ml" / "artifacts" / "candidates" / "phase-01" / "split_manifest.json"
DEFAULT_OUT = ROOT / "ml" / "artifacts" / "candidates" / "phase-02"
PHASE1_METRICS = ROOT / "ml" / "artifacts" / "candidates" / "phase-01" / "metrics.json"
REPORT_PATH = (
    ROOT / "ml" / "specs" / "seagrass-ml-improvement" / "reports" / "PHASE_2_IMBALANCE.md"
)
