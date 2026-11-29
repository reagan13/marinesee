"""Regression checks for the training boundary and paired promotion rule."""

import unittest
from unittest.mock import patch

from .followup import group_weights
from .modeling import BASELINE, tune
from .run import evaluate
from .split import evaluation_rows, group_index, pick_roles, training_rows


class ProtocolTests(unittest.TestCase):
    def test_a_held_group_excludes_siblings_but_only_cleared_photos_are_scored(self):
        clear = {"role": "validation_0", "quality": "cleared", "group_id": "a"}
        weak = clear | {"quality": "weak_source_label"}
        reserved = clear | {"role": "test", "group_id": "b"}
        rows = [clear, weak, reserved]
        self.assertEqual(evaluation_rows(rows, "validation_0"), [clear])
        self.assertEqual(training_rows(rows, 0), [])
        self.assertEqual(training_rows(rows, 1), [clear, weak])
        self.assertEqual(training_rows(rows), [clear, weak])

    def test_two_cleared_groups_supply_development_and_three_supply_a_test(self):
        self.assertEqual(set(pick_roles({"1", "2"}).values()), {"validation_0", "validation_1"})
        self.assertEqual(set(pick_roles({"1", "2", "3"}).values()),
                         {"validation_0", "validation_1", "test"})

    def test_a_duplicate_source_cannot_be_split(self):
        rows = [{"group_id": group, "photo_id": "shared"} for group in ("a", "b")]
        with self.assertRaisesRegex(ValueError, "Capture groups split"):
            group_index(rows, "photo_id")

    def test_higher_median_alone_does_not_promote_and_two_rejections_stop(self):
        rows = [{"role": f"validation_{fold}", "quality": "cleared", "label": label,
                 "group_id": f"{fold}-{label}", "path": f"{fold}-{label}"}
                for fold in range(2) for label in ("a", "b")]
        features = {row["path"]: [1.0] for row in rows}

        def folds(first, second):
            return [{"training": {"per_species": {}},
                     "training_on_validation_species": {"macro_f1": 0.95, "hinge_loss": 0.1},
                     "validation": {"macro_f1": score, "hinge_loss": 1.0}}
                    for score in (first, second)]

        with patch("ml.experiments.nine_species.modeling.fold_metrics",
                   side_effect=[folds(0.2, 0.3), folds(0.2, 0.6), folds(0.1, 0.4)]):
            config, trials, reason = tune(rows, features)
        self.assertEqual(config, BASELINE)
        self.assertEqual([trial["accepted"] for trial in trials], [True, False, False])
        self.assertEqual(reason, "two_consecutive_rejections")

    def test_single_supported_fold_stops_before_tuning(self):
        row = {"role": "validation_0", "quality": "cleared", "label": "a", "group_id": "a"}
        self.assertEqual(tune([row], {}), (BASELINE, [], "insufficient_group_support"))

    def test_group_weights_equalize_captures_within_each_species(self):
        rows = [{"label": label, "group_id": group}
                for label, group in (("a", "1"), ("a", "1"), ("a", "2"), ("b", "3"))]
        weights = group_weights(rows)
        self.assertAlmostEqual(weights[:2].sum(), weights[2])
        self.assertAlmostEqual(weights[3] / weights[2], 2 ** 0.5)
        self.assertAlmostEqual(weights.mean(), 1.0)

    def test_followup_cannot_use_the_existing_test_split(self):
        with patch("ml.experiments.nine_species.run.load_bundle",
                   return_value=(None, {"evaluation_scope": "development_only"})):
            with self.assertRaisesRegex(ValueError, "fresh, independently cleared test"):
                evaluate(None, None, None)
