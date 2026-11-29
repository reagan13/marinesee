"""Phase 4 declarations: frozen inputs, feature candidates, and test lock.

The split, SVM configuration, validation set, and Phase 3 current augmentation
are fixed. Only the representation varies between conditions. See D-014.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[4]

PHASE = "phase-04-feature-engineering"
OWNER = "Agent 4"
SCHEMA_VERSION = "phase4-1.0"

SEED = 42
IMAGE_SIZE = 256
FEATURE_VERSION = "v3"
FEATURE_LENGTH = 156
V4_FEATURE_LENGTH = 164
V2_FEATURE_LENGTH = 148
MASKED_FEATURE_LENGTH = 156
MAX_PER_CLASS = 400
VARIANT = "all"

EXPECTED_MANIFEST_SHA256 = "6c073420a9f086e56c3df2e31a9cf8262129ef821135a240f474e32360a3eba8"
EXPECTED_SPLIT_FINGERPRINT = "54502bc7fa7bac17ad75086fa685477cab1cd1489d36946451ea473f741127cf"
EXPECTED_COUNTS = {
    "train_real": 1142,
    "val": 245,
    "test": 245,
    "train_base_augmented": 1667,
}

PHASE3_A2_VAL_ACCURACY = 0.5387755102040817
PHASE3_A2_VAL_MACRO_F1 = 0.47443749645258915
PHASE1_REFERENCE_ACCURACY = 0.5387755102040817
PHASE1_REFERENCE_MACRO_F1 = 0.47443749645258915

BEST_PARAMS = {"kernel": "rbf", "C": 100.0, "gamma": 0.01}
CLASS_WEIGHT = None
RANDOM_STATE = SEED
PROBABILITY = False

MATERIALITY_THRESHOLD = 0.005
MATERIALITY_DECISION = "D-008 (OPEN, provisional)"

CONTROL_ID = "F0_v3_control"
AUGMENTATION_CONTROL = "A2_current"
SELECT_K = 64
PCA_COMPONENTS = 32

TEST_ACCESS = {
    "accessed": False,
    "decision": "locked (D-012/D-014)",
    "note": "Test rows counted from the manifest only; no test image opened, loaded, featurized, or scored.",
}

DEFAULT_DATA_ROOT = ROOT / "assets" / "species" / "Seagrass"
DEFAULT_MANIFEST = ROOT / "ml" / "artifacts" / "candidates" / "phase-01" / "split_manifest.json"
DEFAULT_OUT = ROOT / "ml" / "artifacts" / "candidates" / "phase-04"
PHASE3_OUT = ROOT / "ml" / "artifacts" / "candidates" / "phase-03"
PHASE3_CACHE = PHASE3_OUT / "features_cache.npz"
PHASE3_A2_DIR = PHASE3_OUT / "conditions" / "A2_current"
PHASE3_A2_MODEL = PHASE3_A2_DIR / "model.joblib"
PHASE3_A2_METRICS = PHASE3_A2_DIR / "metrics.json"
PHASE1_METRICS = ROOT / "ml" / "artifacts" / "candidates" / "phase-01" / "metrics.json"
REPORT_PATH = ROOT / "reports" / "PHASE_4_FEATURE_ENGINEERING.md"

V3_GROUPS = {
    "color": [0, 102],
    "texture": [102, 138],
    "shape_v2": [138, 148],
    "blade_tip": [148, 156],
    "shape_combined": [138, 156],
}
V4_GROUPS = {
    "color": [0, 102],
    "texture": [102, 138],
    "shape_v2": [138, 148],
    "blade_tip": [148, 156],
    "morphology": [156, 164],
}
MASKED_GROUPS = dict(V3_GROUPS)


@dataclass(frozen=True)
class FeatureCondition:
    id: str
    family: str
    changed_factor: str
    description: str
    source: str
    transform: str
    indices: tuple[int, ...] = ()
    select_k: int | None = None
    pca_components: int | None = None

    @property
    def feature_version(self) -> str:
        return self.id

    @property
    def model_input_length(self) -> int:
        if self.transform == "slice":
            return len(self.indices)
        if self.transform == "select":
            return int(self.select_k or 0)
        if self.transform == "pca":
            return int(self.pca_components or 0)
        return {
            "v3": FEATURE_LENGTH,
            "v4_morph": V4_FEATURE_LENGTH,
            "v3_masked_bg": MASKED_FEATURE_LENGTH,
        }[self.source]


CONDITIONS: tuple[FeatureCondition, ...] = (
    FeatureCondition(
        id="F0_v3_control",
        family="control",
        changed_factor="none (control: A2_current augmentation, v3 features)",
        description="Phase 3 augmentation control with the frozen v3 feature vector.",
        source="v3",
        transform="identity",
    ),
    FeatureCondition(
        id="F1_color_only",
        family="ablation",
        changed_factor="color features only",
        description="102 color features; texture and shape removed.",
        source="v3",
        transform="slice",
        indices=tuple(range(0, 102)),
    ),
    FeatureCondition(
        id="F2_texture_only",
        family="ablation",
        changed_factor="texture features only",
        description="36 GLCM texture features; color and shape removed.",
        source="v3",
        transform="slice",
        indices=tuple(range(102, 138)),
    ),
    FeatureCondition(
        id="F3_shape_only",
        family="ablation",
        changed_factor="shape features only",
        description="18 shape, blade, and tip features; color and texture removed.",
        source="v3",
        transform="slice",
        indices=tuple(range(138, 156)),
    ),
    FeatureCondition(
        id="F4_no_color",
        family="ablation",
        changed_factor="color removed",
        description="Texture and shape features without color.",
        source="v3",
        transform="slice",
        indices=tuple(range(102, 156)),
    ),
    FeatureCondition(
        id="F5_no_texture",
        family="ablation",
        changed_factor="texture removed",
        description="Color and shape features without GLCM texture.",
        source="v3",
        transform="slice",
        indices=tuple(range(0, 102)) + tuple(range(138, 156)),
    ),
    FeatureCondition(
        id="F6_no_shape",
        family="ablation",
        changed_factor="shape removed",
        description="Color and texture features without shape.",
        source="v3",
        transform="slice",
        indices=tuple(range(0, 138)),
    ),
    FeatureCondition(
        id="F7_morph_v4",
        family="morphology",
        changed_factor="eight morphology features appended",
        description="Frozen v3 plus blade width, tip taper, skeleton density, and solidity changes.",
        source="v4_morph",
        transform="identity",
    ),
    FeatureCondition(
        id="F8_masked_bg_v3",
        family="segmentation",
        changed_factor="non-plant pixels masked before v3 extraction",
        description="Frozen v3 extracted after replacing non-plant pixels with a local border median.",
        source="v3_masked_bg",
        transform="identity",
    ),
    FeatureCondition(
        id="F9_select64_v3",
        family="selection",
        changed_factor="64 of 156 v3 features selected",
        description="Train-only SelectKBest(f_classif, k=64) applied to the frozen v3 vector.",
        source="v3",
        transform="select",
        select_k=SELECT_K,
    ),
    FeatureCondition(
        id="F10_pca32_v3",
        family="reduction",
        changed_factor="32 principal components of the v3 vector",
        description="Train-only PCA(32) applied to the frozen v3 vector.",
        source="v3",
        transform="pca",
        pca_components=PCA_COMPONENTS,
    ),
    FeatureCondition(
        id="F11_morph_select64_v4",
        family="combined",
        changed_factor="v4 morphology plus 64 selected features",
        description="Train-only SelectKBest(f_classif, k=64) applied to the v4 morphology vector.",
        source="v4_morph",
        transform="select",
        select_k=SELECT_K,
    ),
)

CONDITION_IDS: tuple[str, ...] = tuple(condition.id for condition in CONDITIONS)


def condition(condition_id: str) -> FeatureCondition:
    for item in CONDITIONS:
        if item.id == condition_id:
            return item
    raise KeyError(condition_id)


def base_feature_spec(item: FeatureCondition) -> dict[str, Any]:
    if item.source == "v4_morph":
        return {
            "version": item.feature_version,
            "source_version": "v4_morph",
            "base_version": "v3",
            "length": V4_FEATURE_LENGTH,
            "indices": list(range(V4_FEATURE_LENGTH)),
            "groups": V4_GROUPS,
            "input": "prepared plant crop, 256x256 RGB; v3 plus morphology",
            "transform": "identity",
            "morphology": {
                "features": [
                    "blade_width_cv",
                    "blade_width_contrast",
                    "skeleton_density",
                    "branch_point_density",
                    "tip_taper_ratio",
                    "tip_mean_width",
                    "solidity",
                    "extent",
                ],
                "count": 8,
                "indices": [156, 164],
            },
        }
    if item.source == "v3_masked_bg":
        return {
            "version": item.feature_version,
            "source_version": "v3_masked_bg",
            "base_version": "v3",
            "length": MASKED_FEATURE_LENGTH,
            "indices": list(range(MASKED_FEATURE_LENGTH)),
            "groups": MASKED_GROUPS,
            "input": "prepared plant crop, 256x256 RGB",
            "transform": "identity",
            "background_rule": "non-plant mask pixels replaced per channel by the local border median",
        }
    return {
        "version": item.feature_version,
        "source_version": "v3",
        "base_version": "v3",
        "length": FEATURE_LENGTH,
        "indices": list(range(FEATURE_LENGTH)),
        "groups": V3_GROUPS,
        "input": "prepared plant crop, 256x256 RGB",
        "transform": "identity",
    }


def transformed_feature_spec(item: FeatureCondition) -> dict[str, Any]:
    spec = base_feature_spec(item)
    spec["version"] = item.feature_version
    spec["condition_id"] = item.id
    spec["family"] = item.family
    if item.transform == "slice":
        spec["transform"] = "slice"
        spec["source_indices"] = list(item.indices)
        spec["indices"] = list(range(len(item.indices)))
        spec["length"] = len(item.indices)
    elif item.transform == "select":
        spec["transform"] = "select_k_best_f_classif"
        spec["source_indices"] = None
        spec["indices"] = list(range(int(item.select_k or 0)))
        spec["length"] = int(item.select_k or 0)
        spec["selection"] = {
            "method": "SelectKBest",
            "score_func": "f_classif",
            "k": int(item.select_k or 0),
            "fit_scope": "train only",
        }
    elif item.transform == "pca":
        spec["transform"] = "pca"
        spec["source_indices"] = None
        spec["indices"] = list(range(int(item.pca_components or 0)))
        spec["length"] = int(item.pca_components or 0)
        spec["reduction"] = {
            "method": "PCA",
            "components": int(item.pca_components or 0),
            "fit_scope": "train only",
        }
    else:
        spec["transform"] = "identity"
    spec["model_input_length"] = item.model_input_length
    spec["no_learned_representation"] = True
    return spec


DECISION_RECORD = "D-014 (Phase 4 authorization)"
