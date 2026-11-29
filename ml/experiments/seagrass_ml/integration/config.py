"""Phase 7 paths and frozen-artifact declarations."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
PHASE = "phase-07-integration"
OWNER = "Agent 7"
SCHEMA_VERSION = "phase7-1.0"

PHASE6 = ROOT / "ml" / "artifacts" / "candidates" / "phase-06"
FROZEN_CONFIG = PHASE6 / "frozen_config.json"
FROZEN_DIR = PHASE6 / "frozen"
OFFICIAL_DIR = PHASE6 / "official_test"
OFFICIAL_METRICS = OFFICIAL_DIR / "official_metrics.json"
OFFICIAL_CHECKS = OFFICIAL_DIR / "official_test_checks.json"
TEST_ACCESS = OFFICIAL_DIR / "test_access.json"

MANIFEST = ROOT / "ml" / "artifacts" / "candidates" / "phase-01" / "split_manifest.json"

ARTIFACT_DIR = ROOT / "ml" / "artifacts" / "v3"
MODEL_NAME = "svm_seagrass_v3.joblib"
MODEL_PATH = ARTIFACT_DIR / MODEL_NAME
REPORT_PATH = ROOT / "reports" / "PHASE_7_INTEGRATION.md"
FINAL_REPORT_PATH = ROOT / "ml" / "specs" / "seagrass-ml-improvement" / "reports" / "FINAL_REPORT.md"
BASELINE_DIRS = (ROOT / "ml" / "artifacts" / "v1", ROOT / "ml" / "artifacts" / "v2")

FEATURE_VERSION = "v3"
FEATURE_LENGTH = 156
IMAGE_SIZE = 256
SEED = 42
STUDY_TARGET = 0.85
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
