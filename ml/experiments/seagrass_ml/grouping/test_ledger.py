"""Integrity checks for the historical-manifest draft ledger."""

import copy
import json
import tempfile
import unittest
from pathlib import Path

from .ledger import build_ledger, load_draft


class LedgerTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        folder = self.root / "Species (all)"
        folder.mkdir()
        self.metadata = folder / "metadata.csv"
        self.metadata.write_text(
            "file,observation,photo_index,source\n"
            "10_1_inat.jpg,10,1,inaturalist\n"
            "10_2_inat.jpg,10,2,inaturalist\n"
            "10_3_inat.jpg,10,3,inaturalist\n"
            "20_1_inat.jpg,20,1,inaturalist\n",
            encoding="utf-8",
        )
        self.audit = self.root / "audit.json"
        self.audit.write_text(json.dumps({
            "threshold_hamming": 8, "selected_images_audited": 1, "groups": [],
        }), encoding="utf-8")
        self.manifest = {
            "species": ["species"],
            "manifest_sha256": "fixture",
            "split_fingerprint": "fixture",
            "counts": {
                "listed": 4, "kept_after_dedup": 2, "after_cap": 1,
                "duplicates_dropped": 1, "train": 0, "val": 0, "test": 1,
            },
            "files": [
                self.photo("10_1", "selected", "a", split="test"),
                self.photo("10_2", "capped", "b"),
                self.photo("10_3", "habitat", "c", reason="habitat"),
                self.photo("20_1", "duplicate", "a"),
            ],
        }

    @staticmethod
    def photo(photo_id, decision, digest, *, split=None, reason=None):
        return {
            "rel_path": f"Species (all)/inaturalist/{photo_id}_inat.jpg",
            "source_folder": "inaturalist",
            "file_sha256": digest * 64,
            "label_slug": "species",
            "decision": decision,
            "split": split,
            "qc_reason_raw": reason,
            "waived_habitat": False,
        }

    def build(self, manifest=None):
        return build_ledger(manifest or self.manifest, self.root, self.audit)

    def test_only_eligible_siblings_enter_draft(self):
        result = self.build()
        selected, excluded = result["observations"]
        self.assertEqual(selected["historical_splits"], ["test"])
        self.assertEqual([row["draft_eligible"] for row in selected["photos"]], [True, True, False])
        self.assertFalse(excluded["draft_selected"])
        self.assertEqual(result["exact_duplicate_clusters"][0]["observation_ids"], ["10", "20"])
        self.assertEqual(result["summary"]["draft_eligible_images"], 2)

    def test_reordered_manifest_produces_same_ledger(self):
        reordered = copy.deepcopy(self.manifest)
        reordered["files"].reverse()
        self.assertEqual(self.build(), self.build(reordered))

    def test_rejects_ambiguous_metadata(self):
        with self.metadata.open("a", encoding="utf-8") as output:
            output.write("10_1_inat.jpg,10,1,inaturalist\n")
        with self.assertRaisesRegex(ValueError, "one matching metadata record"):
            self.build()

    def test_rejects_missing_or_mismatched_metadata(self):
        original = self.metadata.read_text(encoding="utf-8")
        for replacement, message in (
            ("", "one matching metadata record"),
            ("10_2_inat.jpg,99,2,inaturalist\n", "disagree"),
        ):
            with self.subTest(replacement=replacement):
                self.metadata.write_text(
                    original.replace("10_2_inat.jpg,10,2,inaturalist\n", replacement),
                    encoding="utf-8",
                )
                with self.assertRaisesRegex(ValueError, message):
                    self.build()

    def test_rejects_duplicate_paths_and_inconsistent_counts(self):
        repeated = copy.deepcopy(self.manifest)
        repeated["files"].append(repeated["files"][0])
        with self.assertRaisesRegex(ValueError, "Repeated manifest path"):
            self.build(repeated)
        self.manifest["counts"]["listed"] += 1
        with self.assertRaisesRegex(ValueError, "counts disagree"):
            self.build()

    def test_rejects_replaced_historical_manifest_before_reading_metadata(self):
        path = self.root / "manifest.json"
        path.write_text(json.dumps(self.manifest), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "manifest file hash mismatch"):
            load_draft(path, self.root / "missing", self.audit)
