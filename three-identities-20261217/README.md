# Three-identities consumer check v1.0.0 (2026-12-17)

For NOSAI-Federation Discussion #14 (nutstrut, comment 20457272): distinguish
three related identities in a shared regression set —

1. the claim being evaluated (`claim_id` + `claim_version` + `claim_sha256`
   recomputed from the claim text),
2. the evidence and assumptions under which it was evaluated (source core
   revision/locator/url + evidence id/sha256 pairs + scope), and
3. the resulting assessment (evaluator, bound claim hash, verdict, reason
   codes, supported scope, aggregation rule).

Inputs (pinned JSON data only; no REMORA code executed):
- v1.1: darklordVirtual/REMORA-research@6c9ec7266289988849aec109b87c7b520e7ee654
  provenance/REMORA-ATTRIBUTION-INVENTORY-v1.json
  sha256 5fd60a6558e479b69165240f6b60fceb237c45100fe5e5673b5701873b7a5074
- v1.2 draft: PR #1368 head b090174f9f23bfcabc9b63e776927d21f13b14b1
  same path, sha256 0e3cebe0e63507ae1511e89bf0ff9c22223e0c1919c3a8b0e0743ae5ea67ec3f

Rerun (checker fetches the two pinned JSON inputs):
    python3 three_identities_check_v1.py
Expected last lines: negative_controls_detected 12/12 and
positive_controls_classified 1/1. Full expected output: EXPECTED-OUTPUT.txt.
Pasteable regression rows: regression-set.json.

Evidence-change classes, recomputed from raw fields: `material_change`
(an original evidence id+sha256 pair removed/altered, or the core source
revision/locator/url changed), `corroboration_added` (strict superset of
evidence pairs, core source unchanged), `unchanged`.

Record: 2026-12-17, Linux x86_64, Python 3.12.3, same-operator, double run
byte-identical. This checks record discipline only; it executes no REMORA
code, verifies no signature, and establishes no completeness, priority,
lineage or adoption.
