"""Tests for Phase 6 metric normalization, ranking, and freeze hashing."""

from __future__ import annotations

import unittest

import numpy as np

from ml.experiments.seagrass_ml.svm.metrics import metric_document

from . import config
from .checks import _walk_keys
from .comparison import rank_candidates
from .freeze import canonical_hash


class Phase6Tests(unittest.TestCase):
    def test_metric_normalization_is_stable(self) -> None:
        y_true = np.array(["a", "a", "b", "b"], dtype=str)
        y_pred = np.array(["a", "b", "b", "b"], dtype=str)
        first = metric_document(y_true, y_pred)
        second = metric_document(y_true, y_pred)
        self.assertEqual(first, second)
        self.assertEqual(first["per_class"]["a"]["support"], 2)

    def test_ranking_tie_break_is_deterministic(self) -> None:
        rows = [
            {
                "id": item.id,
                "changed_factors": 0,
                "has_probability": item.has_probability,
                "order": item.order,
                "validation": {"macro_f1": 0.5, "accuracy": 0.5},
            }
            for item in config.CANDIDATES
        ]
        self.assertEqual(rank_candidates(rows)[0]["id"], config.CONTROL_ID)
        self.assertEqual([row["id"] for row in rank_candidates(rows)], [row["id"] for row in rank_candidates(rows)])

    def test_freeze_hash_changes_with_config(self) -> None:
        first = canonical_hash({"selected": "a", "params": {"C": 100}})
        second = canonical_hash({"params": {"C": 100}, "selected": "a"})
        changed = canonical_hash({"selected": "a", "params": {"C": 10}})
        self.assertEqual(first, second)
        self.assertNotEqual(first, changed)

    def test_no_test_metrics_key(self) -> None:
        self.assertEqual(_walk_keys({"test_access": {"accessed": False}}), [])
        self.assertEqual(_walk_keys({"test_metrics": {"accuracy": 1.0}}), ["test_metrics"])


if __name__ == "__main__":
    unittest.main()
