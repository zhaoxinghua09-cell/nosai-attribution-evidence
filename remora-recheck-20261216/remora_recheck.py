#!/usr/bin/env python3
"""Consumer recheck of REMORA attribution inventory fixes at PR #1368 head.
Reads only two pinned inventory JSON data files. Executes no REMORA code.
Negative controls are in-memory mutations of the new inventory."""
import copy, hashlib, json, sys, urllib.request
from collections import Counter

PINNED = {
 "v11": "https://raw.githubusercontent.com/darklordVirtual/REMORA-research/6c9ec7266289988849aec109b87c7b520e7ee654/provenance/REMORA-ATTRIBUTION-INVENTORY-v1.json",
 "v12": "https://raw.githubusercontent.com/darklordVirtual/REMORA-research/b090174f9f23bfcabc9b63e776927d21f13b14b1/provenance/REMORA-ATTRIBUTION-INVENTORY-v1.json"}

def load_url(u):
    raw = urllib.request.urlopen(u, timeout=60).read()
    return json.loads(raw), hashlib.sha256(raw).hexdigest()

def by_id(inv): return {r["id"]: r for r in inv["records"]}
def claim_hash(text): return hashlib.sha256(text.encode()).hexdigest()

def gaps(v11, v12, h11):
    g, a, b = [], by_id(v11), by_id(v12)
    if v12.get("previous_inventory_sha256") != h11: g.append("previous_hash_mismatch")
    if set(a) != set(b): g.append("record_id_set_changed")
    corr = [c for r in v12["records"] for c in r.get("corrections", [])]
    if v12.get("corrections_count") != len(corr): g.append("corrections_count_mismatch")
    for r in v12["records"]:
        old = a.get(r["id"], {})
        # claim identity: version + hash recomputed from the claim text itself
        if not r.get("claim_version") or not r.get("claim_sha256"):
            g.append(f"claim_unversioned:{r['id']}")
        elif claim_hash(r["claim"]) != r["claim_sha256"]:
            g.append(f"claim_hash_mismatch:{r['id']}")
        if claim_hash(old.get("claim", "")) != r.get("claim_in_previous_inventory_sha256"):
            g.append(f"previous_claim_hash_mismatch:{r['id']}")
        if old.get("claim") != r.get("claim"):
            if (r.get("claim_version") or 1) < 2: g.append(f"changed_claim_not_versioned:{r['id']}")
            sup = r.get("supersedes") or []
            if not any(s.get("claim") == old.get("claim") and
                       s.get("claim_sha256") == claim_hash(old["claim"]) for s in sup):
                g.append(f"supersedes_missing_old_claim:{r['id']}")
        elif (r.get("claim_version") or 1) != 1:
            g.append(f"unchanged_claim_version_bumped:{r['id']}")
        if not r["claim_id"].endswith(":" + r["id"]):
            g.append(f"claim_id_record_mismatch:{r['id']}")
        # actor separation: producer reasons must not sit under a reviewer
        prod = set((r.get("producer_response") or {}).get("reason_codes", []))
        asmt = r.get("assessment") or {}
        if prod & set(asmt.get("reason_codes", [])):
            g.append(f"producer_reasons_under_reviewer:{r['id']}")
        if asmt.get("assessed_by"):
            # applicability flag must agree with the hashes, recomputed here
            expect = asmt.get("assessed_claim_sha256") == r.get("claim_sha256")
            if asmt.get("applies_to_current_claim") is not expect:
                g.append(f"applies_flag_disagrees_with_hashes:{r['id']}")
            if asmt.get("assessed_claim_sha256") != claim_hash(old.get("claim", "")):
                g.append(f"assessment_not_bound_to_reviewed_claim:{r['id']}")
        s = r.get("source", {}); rr = s.get("revision_resolution") or {}
        if not s.get("revision") and not s.get("revision_status"):
            g.append(f"null_revision_without_status:{r['id']}")
        if rr.get("bound") and rr.get("evidence_time") != "established_later":
            g.append(f"bound_presented_as_observed:{r['id']}")
    pa, ext = b.get("PA-SRC-003", {}), b.get("EXT-APS-06", {})
    if pa.get("assessment", {}).get("applies_to_current_claim") is not False:
        g.append("pa_src_003_stale_finding_marked_current")
    if pa.get("assessment", {}).get("reason_codes") != ["source_revision_absent", "source_paths_absent"]:
        g.append("pa_src_003_reviewer_reasons_changed")
    if ext.get("assessment", {}).get("applies_to_current_claim") is not True:
        g.append("ext_aps_06_unchanged_claim_marked_stale")
    return sorted(set(g))

def main():
    v11, h11 = load_url(PINNED["v11"]); v12, h12 = load_url(PINNED["v12"])
    b = by_id(v12)
    print(f"v1.1 sha256 {h11} records {len(v11['records'])}")
    print(f"v1.2-head sha256 {h12} records {len(v12['records'])} corrections {v12.get('corrections_count')}")
    print("claim_version", dict(sorted(Counter(r["claim_version"] for r in v12["records"]).items())))
    print("evidence_time", dict(sorted(v12["evidence_time_counts"].items())))
    dup = [c for c in Counter(r["claim_sha256"] for r in v12["records"]).values() if c > 1]
    print(f"duplicate_claim_hash_groups {len(dup)} records_sharing_a_claim_hash {sum(dup)}")
    base = gaps(v11, v12, h11)
    print("actual_gaps", len(base))
    for x in base: print(" GAP", x)
    def mut(name, fn):
        m = copy.deepcopy(v12); fn(by_id(m), m)
        hit = [x for x in gaps(v11, m, h11) if x not in base]
        print(f"negative {name}: {'detected' if hit else 'MISSED'} {hit}")
        return bool(hit)
    results = [
      # nutstrut control 1: authentic v1 finding re-attached to corrected v2
      mut("stale_finding_marked_current", lambda r, m: r["PA-SRC-003"]["assessment"].update(applies_to_current_claim=True)),
      mut("assessment_rebound_to_new_claim", lambda r, m: r["PA-SRC-003"]["assessment"].update(assessed_claim_sha256=r["PA-SRC-003"]["claim_sha256"])),
      # nutstrut control 2: producer reason moved into reviewer assessment
      mut("producer_reason_under_reviewer", lambda r, m: r["PA-SRC-003"]["assessment"]["reason_codes"].append("revision_established_later")),
      mut("claim_text_edited_hash_kept", lambda r, m: r["PA-SRC-003"].update(claim=r["PA-SRC-003"]["claim"] + " (edited)")),
      mut("claim_version_reset_to_1", lambda r, m: r["PA-SRC-003"].update(claim_version=1)),
      mut("supersedes_dropped", lambda r, m: r["PA-SRC-003"].pop("supersedes")),
      mut("claim_id_swap", lambda r, m: (r["PA-SRC-003"].update(claim_id=r["EXT-APS-06"]["claim_id"]),
                                        r["EXT-APS-06"].update(claim_id="remora-attribution-v1:PA-SRC-003"))),
      mut("previous_hash_altered", lambda r, m: m.update(previous_inventory_sha256="0" * 64)),
      mut("corrections_count_altered", lambda r, m: m.update(corrections_count=51)),
      mut("reviewer_reasons_dropped", lambda r, m: r["PA-SRC-003"]["assessment"].update(reason_codes=[])),
      mut("unchanged_claim_marked_stale", lambda r, m: r["EXT-APS-06"]["assessment"].update(applies_to_current_claim=False)),
      mut("null_revision_without_status", lambda r, m: r["PA-SRC-006"]["source"].pop("revision_status", None)),
    ]
    # claim_id swap is only detectable via the id/claim_id binding; check it directly
    print(f"negative_controls_detected {sum(results)}/{len(results)}")
    return 0 if not base and all(results) else 1

if __name__ == "__main__":
    sys.exit(main())
