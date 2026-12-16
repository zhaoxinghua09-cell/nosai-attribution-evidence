# REMORA inventory consumer check (2026-12-16)

Independent consumer assessment requested in NOSAI Discussion #14
(comments 20437973, 20437993; nutstrut 20438064).

Inputs (pinned, not executed):
- v1.1: darklordVirtual/REMORA-research@6c9ec7266289988849aec109b87c7b520e7ee654
  provenance/REMORA-ATTRIBUTION-INVENTORY-v1.json
  sha256 5fd60a6558e479b69165240f6b60fceb237c45100fe5e5673b5701873b7a5074
- v1.2 draft: PR #1368 head c6c4d5bff802ff1537f6f200375cae300515c32c
  same path, sha256 7f3b990e8126a4f9721580ecad1beab99858b8ddb3ca629d4d7da916e6268c4a

Rerun (download the two pinned JSON files as v11.json / v12.json):
    python3 remora_consumer_check.py v11.json v12.json
Expected last line: negative_controls_detected 14/14

Record: 2026-12-16, Linux x86_64, Python 3.12.3, same-operator,
double run byte-identical. This checks record discipline and
consumer-visible evolution v1.1 -> XR-0001 -> v1.2. It does not
execute REMORA code, verify signatures, or establish completeness,
priority, lineage, or adoption.

Actual gaps found (2):
1. PA-SRC-003 claim text was materially corrected but claim_id is
   unchanged and carries no claim version/hash.
2. PA-SRC-003 top-level assessment is credited to
   eddyflores100-lang (XR-0001, on v1.1) yet adds producer reason
   codes revision_established_later and source_revision_not_recorded,
   absent from XR-0001's own two reason codes. The nested
   external_reviews record preserves the original; a consumer
   importing only assessment would misattribute the added reasons.

Also noted outside the JSON: PR #1368 body still says 51
corrections and lists gaps the head inventory says are closed;
the inventory itself counts 110 corrections.
