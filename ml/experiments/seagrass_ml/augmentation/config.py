"""Phase 3 declarations: frozen inputs, six augmentation conditions, test lock.

The SVM, feature version, split manifest, and validation set are fixed. Only the
train-only augmentation policy changes between conditions. See D-012/D-013.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]

PHASE = "phase-03-augmentation"
OWNER = "Agent 3"
SCHEMA_VERSION = "phase3-1.0"
EXPECTED_COMMIT = "4189a49a41b99ce345230cfa720020f7aa4654d8"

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

# Phase 2 C1 control reference (class_weight=None, probability=False).
PHASE2_C1_VAL_ACCURACY = 0.5387755102040817
PHASE2_C1_VAL_MACRO_F1 = 0.47443749645258915

# Fixed SVM. The grid and feature extractor are not varied in this phase.
BEST_PARAMS = {"kernel": "rbf", "C": 100.0, "gamma": 0.01}
CLASS_WEIGHT = None
RANDOM_STATE = SEED
PROBABILITY = False

# Promotion rule: D-008 is OPEN; +0.005 is used provisionally.
MATERIALITY_THRESHOLD = 0.005
MATERIALITY_DECISION = "D-008 (OPEN, provisional)"

# Declared augmentation families. No hue transform is present in any family.
GEOMETRIC_KINDS: tuple[str, ...] = (
    "hflip",
    "rot15",
    "rot-15",
    "rot25",
    "rot-25",
    "scale85",
    "scale115",
)
PHOTOMETRIC_FACTORS: tuple[float, ...] = (0.94, 0.88, 1.06, 1.12)
PHOTOMETRIC_KINDS: tuple[str, ...] = (
    "bright-0.94",
    "bright-0.88",
    "bright-1.06",
    "bright-1.12",
)
MAX_COPIES_PER_PHOTO = 3

# Phase 1 validation F1 < 0.50 (halophila_minor is exactly 0.50, excluded).
WEAK_CLASSES: tuple[str, ...] = (
    "cymodocea_rotundata",
    "cymodocea_serrulata",
    "halodule_pinifolia",
    "halodule_uninervis",
)
TARGET_PER_WEAK_CLASS = 300

BASELINE_ID = "A1_none"
CONTROL_ID = "A2_current"
TEST_ACCESS = {"accessed": False, "decision": "locked (D-012/D-013)"}


@dataclass(frozen=True)
class Condition:
    id: str
    family: str
    changed_factor: str
    description: str
    kinds: tuple[str, ...]
    max_copies: int
    target_per_class: int | None = None
    weak_classes: tuple[str, ...] = ()


CONDITIONS: tuple[Condition, ...] = (
    Condition(
        id="A1_none",
        family="none",
        changed_factor="no augmentation (real train only)",
        description="Real train rows only; validation and test untouched.",
        kinds=(),
        max_copies=0,
    ),
    Condition(
        id="A2_current",
        family="current",
        changed_factor="current curated augmentation, class_weight=None (phase control)",
        description="Exact call to ml.src.augment.augment_train; seed 42, dynamic stop.",
        kinds=(),
        max_copies=MAX_COPIES_PER_PHOTO,
    ),
    Condition(
        id="A3_geometric",
        family="geometric",
        changed_factor="geometric-only copies with the current assignment/stop",
        description="hflip, +-15/25 degree rotations, scale 0.85/1.15; no brightness.",
        kinds=GEOMETRIC_KINDS,
        max_copies=MAX_COPIES_PER_PHOTO,
    ),
    Condition(
        id="A4_photometric",
        family="photometric",
        changed_factor="brightness-only copies with the current assignment/stop",
        description="HSV-value factors 0.94/0.88/1.06/1.12; hue unchanged.",
        kinds=PHOTOMETRIC_KINDS,
        max_copies=MAX_COPIES_PER_PHOTO,
    ),
    Condition(
        id="A5_combined",
        family="combined",
        changed_factor="controlled 2:1 geometric:photometric composition",
        description="3 copies=2G+1P, 2 copies=1G+1P, 1 copy alternates G/P by source order.",
        kinds=GEOMETRIC_KINDS + PHOTOMETRIC_KINDS,
        max_copies=MAX_COPIES_PER_PHOTO,
    ),
    Condition(
        id="A6_targeted",
        family="targeted",
        changed_factor="weak-class-only augmentation to 300 total from real images",
        description="Four Phase 1 weak classes only; current mixed kinds; strong classes real-only.",
        kinds=(),
        max_copies=MAX_COPIES_PER_PHOTO,
        target_per_class=TARGET_PER_WEAK_CLASS,
        weak_classes=WEAK_CLASSES,
    ),
)

CONDITION_IDS: tuple[str, ...] = tuple(item.id for item in CONDITIONS)


def condition(condition_id: str) -> Condition:
    for item in CONDITIONS:
        if item.id == condition_id:
            return item
    raise KeyError(condition_id)


DEFAULT_DATA_ROOT = ROOT / "assets" / "species" / "Seagrass"
DEFAULT_MANIFEST = ROOT / "ml" / "artifacts" / "candidates" / "phase-01" / "split_manifest.json"
DEFAULT_OUT = ROOT / "ml" / "artifacts" / "candidates" / "phase-03"
PHASE2_CACHE = ROOT / "ml" / "artifacts" / "candidates" / "phase-02" / "features_cache.npz"
PHASE2_C1_DIR = (
    ROOT / "ml" / "artifacts" / "candidates" / "phase-02" / "conditions" / "C1_control_none"
)
PHASE1_METRICS = ROOT / "ml" / "artifacts" / "candidates" / "phase-01" / "metrics.json"
REPORT_PATH = (
    ROOT / "ml" / "specs" / "seagrass-ml-improvement" / "reports" / "PHASE_3_AUGMENTATION.md"
)
