"""Generate PHASE_1_BASELINE.md from candidate artifacts.

No number is hand-copied: every value is read from the phase-01 JSON evidence.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from ml.experiments.seagrass_ml.common.hashing import read_json

ROOT = Path(__file__).resolve().parents[4]
REPORT = ROOT / "ml" / "specs" / "seagrass-ml-improvement" / "reports" / "PHASE_1_BASELINE.md"


def fmt(value: object) -> str:
    if isinstance(value, bool):
        return "PASS" if value else "FAIL"
    if isinstance(value, float):
        return f"{value:.10g}"
    return str(value)


def build_report(out_dir: Path) -> str:
    p = read_json(out_dir / "provenance.json")
    s = read_json(out_dir / "reproduction_summary.json")
    rr = read_json(out_dir / "run_record.json")
    chk = read_json(out_dir / "phase1_checks_manifest.json")
    cmp = read_json(out_dir / "baseline_comparison.json")
    smoke = read_json(out_dir / "smoke_test.json")
    neg = read_json(out_dir / "schema_negative_test.json")
    prot = read_json(out_dir / "protected_artifact_hashes.json")
    nd0 = read_json(out_dir / "near_duplicate_audit_thr0.json")
    nd8 = read_json(out_dir / "near_duplicate_audit_thr8.json")
    repair = read_json(out_dir / "metadata_repair.json")
    manifest = read_json(out_dir / "split_manifest.json")
    env = p["environment"]
    c = p["counts"]
    ac109_met = (
        chk["manifest_hash"] == p["manifest_sha256"]
        and repair["proof_unchanged"]["manifest_sha256"] == p["manifest_sha256"]
        and "No split changed" in nd8["note"]
    )

    L: list[str] = []
    add = L.append
    add("# Phase 1 Baseline Report")
    add("")
    add("**Phase:** 1 — Baseline and Reproducibility  ")
    add("**Status:** REVIEW_REQUIRED (Agent 1 revision complete; orchestrator approval pending)  ")
    add("**Owner:** Agent 1  ")
    add(f"**Date:** {rr['date']}  ")
    add(f"**Commit:** {p['commit']} (branch `{p['branch']}`)")
    add("")
    add("## Summary")
    add("The curated baseline was reproduced with shared `ml/src` functions from a Phase 1")
    add("runner that writes only to `ml/artifacts/candidates/phase-01/`. The frozen model,")
    add("split, features, augmentation, labels and metrics are unchanged. Metadata defects")
    add("were repaired without retraining (`metadata_repair.json`). Test metrics are labeled")
    add("**authorized baseline reproduction (D-010)** and are evidence-only; test remains")
    add("locked for Phases 2–5 and was never used for selection. D-010 was recorded by the")
    add("orchestrator in `DECISIONS.md`; no new decision is requested here.")
    add("")
    add("## Environment and data root (generated from provenance.json)")
    add(f"- Python: {env['python']}")
    add(f"- Platform: {env['platform']}")
    add("- Key packages: " + ", ".join(
        f"{name} {env[name]}" for name in ("numpy", "sklearn", "skimage", "scipy", "PIL", "joblib", "tqdm")
    ))
    add(f"- Data root: `{p['data_root']}`")
    add(f"- Seed/split: {p['seed']}, stratified 70/15/15, max_per_class "
        f"{p['config']['max_per_class']}, variant `{p['config']['variant']}`")
    add(f"- Timestamps (UTC): started {p['started_at']}; finished/recorded {p['recorded_at']}")
    add("")
    add("Metadata-only repair (model/metrics unchanged): `metadata_repair.json` — "
        f"n_train_real {repair['fixes']['counts.n_train_real']['from']} → "
        f"{repair['fixes']['counts.n_train_real']['to']}, "
        f"recorded_at {repair['fixes']['recorded_at']['from']} → "
        f"{repair['fixes']['recorded_at']['to']}, "
        f"model SHA-256 `{repair['proof_unchanged']['model_sha256_after']}`, "
        f"metric fingerprint `{repair['proof_unchanged']['metric_fingerprint_after']}`.")
    add("")
    add("Evidence: `provenance.json`, `run_record.json`, `reproduction_summary.json`, `metadata_repair.json`")
    add("")
    add("## Manifest and key counts")
    add(f"- Manifest: `split_manifest.json` — `manifest_sha256` `{p['manifest_sha256']}`")
    add(f"- Path-independent `split_fingerprint`: `{p['split_fingerprint']}`")
    add(f"- Determinism: {fmt(chk['manifest_determinism']['pass'])} — two builds, "
        f"hash1 `{chk['manifest_determinism']['hash1']}`, hash2 `{chk['manifest_determinism']['hash2']}`, "
        f"files_same {fmt(chk['manifest_determinism']['files_same'])}, "
        f"counts_same {fmt(chk['manifest_determinism']['counts_same'])}, "
        f"matches_saved_manifest {fmt(chk['manifest_determinism']['matches_saved_manifest'])}")
    add(f"- Counts: listed **{c['listed']}**, kept **{c['kept']}**, skipped **{c['skipped']}**, "
        f"after cap **{c['after_cap']}**, train **{c['n_train_real']}** real + "
        f"{c['n_train_augmented']} augmented, val **{c['n_val']}**, test **{c['n_test']}**")
    add(f"- Habitat waived slugs: "
        f"{', '.join(manifest['counts']['habitat_waived_slugs']) or 'none'}")
    add(f"- Manifest vs shared `select_leaf_frames` selection: "
        f"{fmt(chk['manifest_vs_shared_selection']['pass'])}")
    add(f"- Count consistency (all six invariants): {fmt(chk['counts_consistency']['pass'])}")
    add("")
    add("Evidence: `split_manifest.json`, `manifest_sha256.txt`, `phase1_checks_manifest.json`")
    add("")
    add("## Baseline reproduction results")
    add(f"Reference: `ml/artifacts/v2/metrics.json` and "
        f"`ml/artifacts/runs/20261106T172238348Z-svm/record.md` (control `{cmp['control_id']}`).")
    add("Full field-by-field comparison with absolute deltas: `baseline_comparison.json` "
        f"(all_pass {fmt(cmp['all_pass'])}).")
    add("")
    add("| Field | Reference | Reproduced | Abs delta | Result |")
    add("|---|---:|---:|---:|---|")
    for name, item in cmp["fields"].items():
        add(f"| {name} | {fmt(item['reference'])} | {fmt(item['reproduced'])} | "
            f"{fmt(item['abs_delta']) if item['abs_delta'] is not None else 'n/a'} | "
            f"{fmt(item['pass'])} |")
    add("")
    add(f"Test access: `{cmp['test_access']['decision']}` — {cmp['test_access']['label']}. "
        "No tuning used this score.")
    add("")
    add("Evidence: `baseline_comparison.json`, `reproduction_summary.json`, `metrics.json`, `run_record.json`")
    add("")
    add("## Integrity and leakage checks")
    add(f"- Split integrity: **{fmt(chk['split_integrity']['pass'])}** "
        f"({chk['split_integrity']['selected']} selected; "
        f"{chk['split_integrity']['train']}/{chk['split_integrity']['val']}/"
        f"{chk['split_integrity']['test']}; no file in two splits)")
    add(f"- Exact duplicates across splits: **{fmt(chk['exact_duplicates_across_splits']['pass'])}** "
        f"({chk['exact_duplicates_across_splits']['count']})")
    add(f"- Hardened schema on real artifacts: **{fmt(chk['schema_validation_artifacts']['pass'])}**; "
        f"schema sample **{fmt(chk['schema_validation_sample']['pass'])}**")
    add(f"- Negative test `n_train_real=8`: **rejected as expected** "
        f"({fmt(neg['failed_as_expected'])}) — `schema_negative_test.json`")
    add(f"- Test authorization check: **{fmt(chk['test_access']['pass'])}** "
        f"(`{chk['test_access']['decision']}`, note: {chk['test_access']['note']})")
    add(f"- Smoke test (validation image only): **{fmt(smoke['pass'])}** — "
        f"`{smoke['image_rel_path']}` split `{smoke['split']}`, expected `{smoke['expected_slug']}`, "
        f"predicted `{smoke['predicted_slug']}`, confidence {fmt(smoke['confidence'])}, "
        f"top-k {len(smoke['top_k'])}. Single-image disagreement is expected at val accuracy "
        f"{fmt(s['val_accuracy'])}; pass measures load/score integrity. See `smoke_test.json`.")
    add(f"- Near-duplicate audit (dHash on `load_prepared`, report only): threshold 0 — "
        f"{nd0['selected_images_audited']} audited, **{nd0['groups_found']} groups**, "
        f"**{nd0['cross_split_groups']} cross-split groups**, "
        f"{nd0['items_in_cross_split_groups']} items; threshold 8 — "
        f"**{nd8['groups_found']} groups**, **{nd8['cross_split_groups']} cross-split groups**, "
        f"{nd8['items_in_cross_split_groups']} items. See `near_duplicate_audit_thr0.json`, "
        f"`near_duplicate_audit_thr8.json`. No split changed; **D-003 remains open**.")
    if nd8["groups"]:
        add("")
        add("Threshold-8 groups (largest first, truncated list in artifacts):")
        for g in nd8["groups"][:20]:
            add(f"- size {g['size']}, splits {g['splits']}, labels {g['labels']}, "
                f"cross_split {'yes' if g['cross_split'] else 'no'}: "
                + ", ".join(i["rel_path"] for i in g["items"]))
    add("")
    add(f"- Overall `all_pass`: **{fmt(chk['all_pass'])}** (`phase1_checks_manifest.json`)")
    add("")
    add("## Shared-file and artifact protection")
    add(f"- Shared `ml/src` files unchanged during baseline run: **{fmt(p['shared_files_unchanged'])}** "
        "(`shared_file_hash_check.md`, `shared_file_hashes_before.json`, `shared_file_hashes_after.json`)")
    add(f"- Protected baseline artifacts hashed: **{prot['file_count']} files**, "
        f"all present {fmt(prot['all_present'])} (`protected_artifact_hashes.json`)")
    add("- Protected paths git status/diff transcript: `protected_artifacts_git_check.txt` "
        "(v1, v2, runs, run_log.jsonl, run_log.md, root joblib; empty status/diff = unchanged)")
    add("- Candidate outputs written only to `ml/artifacts/candidates/phase-01/`; no append to global run logs")
    add("")
    add("## Acceptance criteria (AC-P1-01..09)")
    add("| ID | Status | Evidence |")
    add("|---|---|---|")
    add(f"| AC-P1-01 | {'MET' if chk['all_pass'] else 'REVIEW_REQUIRED'} | "
        "Environment (generated from `provenance.json`), commit/data root/seed/timestamps in "
        "`provenance.json`, `run_record.json`, `reproduction_summary.json` |")
    add(f"| AC-P1-02 | {'MET' if chk['counts_consistency']['pass'] else 'REVIEW_REQUIRED'} | "
        "`phase1_checks_manifest.json`, `split_manifest.json`, `baseline_comparison.json` |")
    add("| AC-P1-03 | MET | Rel paths, file SHA-256, label, split, source folder, decision/QC/cap/waiver, "
        "`manifest_sha256` and `split_fingerprint`: `split_manifest.json` |")
    add(f"| AC-P1-04 | {'MET' if cmp['all_pass'] else 'REVIEW_REQUIRED'} | "
        "Scores/params/counts match reference: `baseline_comparison.json` |")
    add(f"| AC-P1-05 | {'MET' if prot['all_present'] else 'REVIEW_REQUIRED'} | "
        "`protected_artifact_hashes.json`, `protected_artifacts_git_check.txt`, `shared_file_hash_check.md` |")
    add(f"| AC-P1-06 | {'MET' if chk['schema_validation_artifacts']['pass'] else 'REVIEW_REQUIRED'} | "
        "Typed schemas in `common/schemas/`, semantic checks + negative test: "
        "`phase1_checks_manifest.json`, `schema_validation.json`, `schema_negative_test.json` |")
    add(f"| AC-P1-07 | {'MET' if p['shared_files_unchanged'] else 'REVIEW_REQUIRED'} | "
        "Freeze contract: `TECHNICAL_SPEC.md:189`, `IMPLEMENTATION_PLAN.md:69` (shared `ml/src` is "
        "read-only to agents 2–5 after Phase 1 freeze); hash evidence: "
        "`shared_file_hash_check.md`, `shared_file_hashes_before.json`, `shared_file_hashes_after.json` |")
    add(f"| AC-P1-08 | {'MET' if chk['test_access']['pass'] else 'REVIEW_REQUIRED'} | "
        "D-010 cited; test score is evidence-only, not used for tuning: `run_record.json`, "
        "`reproduction_summary.json`, `baseline_comparison.json` |")
    add(f"| AC-P1-09 | {'MET' if ac109_met else 'REVIEW_REQUIRED'} | "
        f"Threshold-8 audit exists and no split change was made; "
        f"{nd8['cross_split_groups']} cross-split groups reported; D-003 remains open as a separate "
        "decision. Evidence: `near_duplicate_audit_thr8.json`, `phase1_checks_manifest.json` |")
    add("")
    add("Status stays **REVIEW_REQUIRED** until orchestrator approval.")
    add("")
    add("## Risks / limitations")
    add("- Local dataset root only; not Drive-full (D-004). *H. pinifolia* local count remains small.")
    add(f"- Threshold-8 near-duplicate audit found {nd8['groups_found']} groups and "
        f"{nd8['cross_split_groups']} cross-split groups; D-003 remains open. Larger thresholds "
        "and manual review are still possible.")
    add("- Environment differs from the historical run (record has no commit hash); metrics matched "
        "exactly here, but other environments may vary slightly.")
    add("- Eight-class training scope with *Thalassia hemprichii* held out (D-001).")
    add("- sklearn `probability` deprecation warning observed; shared-contract change not made.")
    add("- Test split is locked for Phases 2–5; D-010 does not authorize further test scoring before Phase 6.")
    add("")
    add("## Orchestrator log updates (not applied by Agent 1)")
    add(f"**EXPERIMENT_LOG.md (proposed row):** PHASE01-BASE-REPRO-{rr['date'].replace('-', '')} | "
        "Phase 1 | Agent 1 | " + rr["date"] + f" | {p['commit']} | none (baseline reproduction/freeze) | "
        f"val macro F1 {fmt(s['val_macro_f1'])}, val acc {fmt(s['val_accuracy'])} | "
        "test (authorized baseline reproduction, D-010) acc " + fmt(s["test_accuracy"]) +
        " / macro F1 " + fmt(s["test_macro_f1"]) + f", threshold {fmt(s['threshold'])} | "
        "REVIEW_REQUIRED | `ml/artifacts/candidates/phase-01/run_record.json`")
    add("")
    add("**DECISIONS.md:** D-010 (one-time Phase 1 baseline-reproduction test access) was recorded "
        "by the orchestrator; this revision only cites it. D-001..D-009 remain open as recorded.")
    add("")
    return "\n".join(L)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate the Phase 1 report from artifacts.")
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args()
    text = build_report(args.out_dir.resolve())
    REPORT.write_text(text, encoding="utf-8")
    print(f"wrote {REPORT.relative_to(ROOT)} ({len(text.splitlines())} lines)")


if __name__ == "__main__":
    main()
