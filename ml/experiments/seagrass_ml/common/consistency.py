"""Semantic (cross-field) consistency checks for Phase 1 metadata.

JSON Schema checks types and required keys; these checks verify that the
numbers actually agree with each other. The n_train_real bug (8 vs 1142) is
only detectable here because 8 is a perfectly valid integer.
"""

from __future__ import annotations

from typing import Any


def counts_consistency(counts: dict[str, Any], manifest_counts: dict[str, Any]) -> dict[str, Any]:
    """Check all six count invariants across run metadata and the split manifest."""
    checks: dict[str, bool] = {}

    real = sum(counts["train_real_counts"].values())
    checks["train_real_counts_sum_equals_n_train_real"] = real == counts["n_train_real"]
    checks["n_train_augmented_equals_train_class_counts_sum"] = (
        counts["n_train_augmented"] == sum(counts["train_class_counts"].values())
    )
    checks["after_cap_equals_train_val_test"] = (
        counts["after_cap"] == counts["n_train_real"] + counts["n_val"] + counts["n_test"]
    )
    checks["by_slug_selected_sum_equals_after_cap"] = (
        sum(manifest_counts["by_slug_selected_after_cap_split"].values()) == counts["after_cap"]
    )
    checks["by_slug_kept_sum_equals_kept_after_dedup"] = (
        sum(manifest_counts["by_slug_kept_after_dedup"].values())
        == manifest_counts["kept_after_dedup"]
    )
    checks["listed_equals_kept_plus_skipped"] = (
        manifest_counts["listed"] == counts["kept"] + counts["skipped"]
    )

    return {
        "pass": all(checks.values()),
        "checks": checks,
        "observed": {
            "train_real_counts_sum": real,
            "n_train_real": counts["n_train_real"],
            "n_train_augmented": counts["n_train_augmented"],
            "train_class_counts_sum": sum(counts["train_class_counts"].values()),
            "after_cap": counts["after_cap"],
            "manifest_kept_after_dedup": manifest_counts["kept_after_dedup"],
            "manifest_listed": manifest_counts["listed"],
            "metadata_kept": counts["kept"],
            "metadata_skipped": counts["skipped"],
        },
    }


def manifest_vs_shared_selection(
    manifest_counts: dict[str, Any], selection: dict[str, Any]
) -> dict[str, Any]:
    """Bind the reimplemented waiver logic to live select_leaf_frames output."""
    manifest_kept = manifest_counts["by_slug_kept_after_dedup"]
    shared_kept = selection["by_slug_kept"]
    manifest_listed = manifest_counts["by_slug_listed"]
    shared_listed = selection["by_slug_listed"]
    slugs = sorted(set(manifest_kept) | set(shared_kept))
    per_slug = {
        slug: {
            "manifest": manifest_kept.get(slug),
            "shared": shared_kept.get(slug),
            "match": manifest_kept.get(slug) == shared_kept.get(slug),
        }
        for slug in slugs
    }
    listed_match = manifest_listed == shared_listed
    kept_match = manifest_kept == shared_kept
    return {
        "pass": listed_match and kept_match,
        "by_slug_kept": per_slug,
        "listed_match": listed_match,
        "kept_after_dedup_match": kept_match,
        "manifest_kept_total": sum(manifest_kept.values()),
        "shared_kept_total": sum(shared_kept.values()),
        "note": "select_leaf_frames called on the same data root; no split changed.",
    }
