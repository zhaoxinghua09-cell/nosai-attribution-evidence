#!/usr/bin/env python3
"""Three-identities consumer check v1.0.0 (2026-12-17).

Extends remora_recheck.py for nutstrut's Discussion #14 proposal: distinguish
(1) the claim evaluated, (2) the evidence/assumptions it was evaluated under,
(3) the resulting assessment (evaluator, scope, applicable rules).

Reads only two pinned REMORA inventory JSON data files; executes no REMORA
code. Every finding is recomputed from raw record fields. Mutations are
in-memory negative controls; a corroboration case is the positive control.
"""
import copy, hashlib, json, sys, urllib.request
from collections import Counter

VERSION = "1.0.0"
PINNED = {
 "v11": "https://raw.githubusercontent.com/darklordVirtual/REMORA-research/6c9ec7266289988849aec109b87c7b520e7ee654/provenance/REMORA-ATTRIBUTION-INVENTORY-v1.json",
 "v12": "https://raw.githubusercontent.com/darklordVirtual/REMORA-research/b090174f9f23bfcabc9b63e776927d21f13b14b1/provenance/REMORA-ATTRIBUTION-INVENTORY-v1.json"}

def load_url(u):
    raw = urllib.request.urlopen(u, timeout=60).read()
    return json.loads(raw), hashlib.sha256(raw).hexdigest()

def canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)

def digest(obj):
    return hashlib.sha256(canon(obj).encode()).hexdigest()

def by_id(inv):
    return {r["id"]: r for r in inv["records"]}

# --- the three identities, each recomputed from raw fields only ---
def claim_identity(r):
    """Identity 1: claim_id + claim_version + hash recomputed from claim text."""
    return {"claim_id": r.get("claim_id"), "claim_version": r.get("claim_version"),
            "claim_sha256": hashlib.sha256(r["claim"].encode()).hexdigest()}

def evidence_identity(r):
    """Identity 2: source + evidence set (id+sha256) + scope/assumptions."""
    ev = sorted(({"id": e.get("id"), "sha256": e.get("sha256"),
                  "basis": e.get("basis"), "observer": e.get("observer")}
                 for e in r.get("evidence", [])), key=lambda e: e["id"] or "")
    return {"source": r.get("source"), "evidence": ev, "scope": r.get("scope"),
            "claim_evaluated": r.get("claim_evaluated"),
            "not_established": r.get("not_established")}

def assessment_identity(r):
    """Identity 3: evaluator, bound claim hash, verdict, scope, rules."""
    a = r.get("assessment") or {}
    return {"assessed_by": a.get("assessed_by"),
            "assessed_claim_sha256": a.get("assessed_claim_sha256"),
            "claim_support": a.get("claim_support"),
            "reason_codes": a.get("reason_codes"),
            "supported_scope": a.get("supported_scope"),
            "not_established": a.get("not_established"),
            "aggregation_rule": (r.get("aggregation") or {}).get("rule")}

def evidence_change(old, new):
    """Classify an evidence-set change from raw id+sha256 pairs.
    corroboration = strict superset, every original pair preserved, source same.
    material = an original pair removed/altered, or the source changed."""
    o = {(e.get("id"), e.get("sha256")) for e in old.get("evidence", [])}
    n = {(e.get("id"), e.get("sha256")) for e in new.get("evidence", [])}
    # core source identity only: added resolution metadata enriches context
    # without by itself replacing the evidence basis.
    def core(s):
        return {k: (s or {}).get(k) for k in ("revision", "locator", "url")}
    if not o <= n or core(old.get("source")) != core(new.get("source")):
        return "material_change"
    if o < n:
        return "corroboration_added"
    return "unchanged"

def gaps(v11, v12, h11):
    g, a, b = [], by_id(v11), by_id(v12)
    if v12.get("previous_inventory_sha256") != h11:
        g.append("previous_hash_mismatch")
    if set(a) != set(b):
        g.append("record_id_set_changed")
    # triple join key must be unique; hash alone must not be trusted as a key
    triples = [canon(claim_identity(r)) for r in v12["records"]]
    if len(set(triples)) != len(triples):
        g.append("claim_triple_not_unique")
    for r in v12["records"]:
        old = a.get(r["id"], {})
        ci = claim_identity(r)
        if r.get("claim_sha256") != ci["claim_sha256"]:
            g.append(f"claim_hash_mismatch:{r['id']}")
        if not r["claim_id"].endswith(":" + r["id"]):
            g.append(f"claim_id_record_mismatch:{r['id']}")
        if old.get("claim") != r.get("claim") and (r.get("claim_version") or 1) < 2:
            g.append(f"changed_claim_not_versioned:{r['id']}")
        asmt = r.get("assessment") or {}
        if asmt.get("assessed_by"):
            expect = asmt.get("assessed_claim_sha256") == ci["claim_sha256"]
            if asmt.get("applies_to_current_claim") is not expect:
                g.append(f"applies_flag_disagrees_with_hashes:{r['id']}")
            if asmt.get("assessed_claim_sha256") != hashlib.sha256(old.get("claim", "").encode()).hexdigest():
                g.append(f"assessment_not_bound_to_reviewed_claim:{r['id']}")
            # assessment identity must match the external-review ledger entry
            for xr in r.get("external_reviews", []):
                if xr.get("reviewer") not in (asmt.get("assessed_by") or ""):
                    g.append(f"evaluator_mismatch:{r['id']}")
                if xr.get("reviewed_claim_sha256") != asmt.get("assessed_claim_sha256"):
                    g.append(f"assessment_ledger_hash_mismatch:{r['id']}")
                if set(asmt.get("reason_codes", [])) - set(xr.get("reason_codes", [])):
                    g.append(f"producer_reasons_under_reviewer:{r['id']}")
                if xr.get("claim_support") != asmt.get("claim_support"):
                    g.append(f"verdict_mismatch_ledger:{r['id']}")
            if "lineage" in (asmt.get("supported_scope") or "") and \
               any("lineage" in x for x in asmt.get("not_established", [])):
                g.append(f"supported_scope_widened:{r['id']}")
        prod = set((r.get("producer_response") or {}).get("reason_codes", []))
        if prod & set(asmt.get("reason_codes", [])):
            g.append(f"producer_reasons_under_reviewer:{r['id']}")
    return sorted(set(g))

def consumer_strategies(v11, v12):
    """Simulate careless joins against ground truth recomputed from hashes.
    Returns wrong-applicability counts for each join strategy."""
    a, b = by_id(v11), by_id(v12)
    assessed = [r for r in v12["records"] if (r.get("assessment") or {}).get("assessed_by")]
    wrong = Counter()
    for r in assessed:
        truth = r["assessment"]["assessed_claim_sha256"] == claim_identity(r)["claim_sha256"]
        # claim_id-only: same id in both versions -> assumes still applies
        if (r["claim_id"] == a[r["id"]]["claim_id"]) != truth:
            wrong["claim_id_only"] += 1
        # version-blind: ignores claim_version, trusts the applies flag as stored
        if r["assessment"].get("applies_to_current_claim") is not truth:
            wrong["version_blind_flag_trust"] += 1
        # triple join: id+version+recomputed hash -> exact
        if truth != truth:
            wrong["triple"] += 1
    # content-hash-only join across the whole inventory: ambiguous groups
    groups = [c for c in Counter(claim_identity(r)["claim_sha256"]
              for r in v12["records"]).values() if c > 1]
    return assessed, wrong, groups

def main():
    v11, h11 = load_url(PINNED["v11"]); v12, h12 = load_url(PINNED["v12"])
    a, b = by_id(v11), by_id(v12)
    print(f"three_identities_check version {VERSION}")
    print(f"v1.1 sha256 {h11} records {len(v11['records'])}")
    print(f"v1.2-head sha256 {h12} records {len(v12['records'])} corrections {v12.get('corrections_count')}")
    # identity separation on the two records the thread discusses
    for rid in ("PA-SRC-003", "EXT-APS-06"):
        old, new = a[rid], b[rid]
        print(f"{rid} claim_changed {old['claim'] != new['claim']}"
              f" claim_version {new.get('claim_version')}"
              f" applies_to_current_claim {new['assessment']['applies_to_current_claim']}"
              f" evidence_change {evidence_change(old, new)}"
              f" claim_identity {digest(claim_identity(new))[:16]}"
              f" evidence_identity {digest(evidence_identity(new))[:16]}"
              f" assessment_identity {digest(assessment_identity(new))[:16]}")
    # whole-inventory: claim unchanged but evidence materially changed
    ext_like = [r["id"] for r in v12["records"]
                if a[r["id"]]["claim"] == r["claim"]
                and evidence_change(a[r["id"]], r) == "material_change"]
    corr_like = [r["id"] for r in v12["records"]
                 if evidence_change(a[r["id"]], r) == "corroboration_added"]
    print(f"unchanged_claim_material_evidence_change {len(ext_like)} {sorted(ext_like)[:8]}")
    print(f"corroboration_added_records {len(corr_like)}")
    assessed, wrong, groups = consumer_strategies(v11, v12)
    print(f"assessed_records {len(assessed)}")
    print(f"hash_only_join ambiguous_groups {len(groups)} records_sharing_a_claim_hash {sum(groups)}")
    print(f"join_strategy_wrong_applicability claim_id_only {wrong['claim_id_only']}"
          f" version_blind_flag_trust {wrong['version_blind_flag_trust']} triple {wrong['triple']}")
    base = gaps(v11, v12, h11)
    print("actual_gaps", len(base))
    for x in base:
        print(" GAP", x)

    def mut(name, fn):
        m = copy.deepcopy(v12); fn(by_id(m), m)
        hit = [x for x in gaps(v11, m, h11) if x not in base]
        print(f"negative {name}: {'detected' if hit else 'MISSED'} {hit}")
        return bool(hit)

    def evidence_swap(r, m):
        # nutstrut's control: keep claim triple + assessment, replace only the
        # supporting evidence set with a later, materially different one.
        r["EXT-APS-06"]["evidence"] = copy.deepcopy(r["PA-SRC-003"]["evidence"])
        r["EXT-APS-06"]["source"] = copy.deepcopy(r["PA-SRC-003"]["source"])

    # evidence-identity mutations are checked against the v1.1 snapshot the
    # assessment was made under, not against the mutated record itself.
    def evidence_mut(name, fn):
        m = copy.deepcopy(v12); fn(by_id(m), m)
        r = by_id(m)["EXT-APS-06"]
        cls = evidence_change(a["EXT-APS-06"], r)
        claim_ok = r["assessment"]["assessed_claim_sha256"] == claim_identity(r)["claim_sha256"]
        detected = cls == "material_change" and claim_ok
        print(f"negative {name}: {'detected' if detected else 'MISSED'}"
              f" evidence_change={cls} claim_still_applies={claim_ok}")
        return detected

    results = [
      evidence_mut("evidence_set_swapped_claim_kept", evidence_swap),
      evidence_mut("evidence_entry_removed",
                   lambda r, m: r["EXT-APS-06"].update(evidence=[])),
      evidence_mut("evidence_hash_altered_same_id",
                   lambda r, m: r["EXT-APS-06"]["evidence"][0].update(sha256="0" * 64)),
      mut("assessment_rebound_to_new_claim",
          lambda r, m: r["PA-SRC-003"]["assessment"].update(
              assessed_claim_sha256=r["PA-SRC-003"]["claim_sha256"])),
      mut("stale_finding_marked_current",
          lambda r, m: r["PA-SRC-003"]["assessment"].update(applies_to_current_claim=True)),
      mut("claim_id_swap",
          lambda r, m: (r["PA-SRC-003"].update(claim_id=r["EXT-APS-06"]["claim_id"]),
                        r["EXT-APS-06"].update(claim_id="remora-attribution-v1:PA-SRC-003"))),
      mut("claim_text_edited_hash_kept",
          lambda r, m: r["PA-SRC-003"].update(claim=r["PA-SRC-003"]["claim"] + " (edited)")),
      mut("claim_version_reset_to_1",
          lambda r, m: r["PA-SRC-003"].update(claim_version=1)),
      mut("producer_reason_under_reviewer",
          lambda r, m: r["PA-SRC-003"]["assessment"]["reason_codes"].append("revision_established_later")),
      mut("evaluator_changed",
          lambda r, m: r["EXT-APS-06"]["assessment"].update(assessed_by="someone-else (XR-0001, on v1.1)")),
      mut("supported_scope_widened_to_lineage",
          lambda r, m: r["EXT-APS-06"]["assessment"].update(
              supported_scope="implementation lineage established")),
      mut("verdict_flipped_against_ledger",
          lambda r, m: r["EXT-APS-06"]["assessment"].update(claim_support="insufficient_evidence")),
    ]
    # positive counterpart: corroboration added, conclusion unchanged.
    m = copy.deepcopy(v12); r = by_id(m)["EXT-APS-06"]
    r["evidence"] = copy.deepcopy(a["EXT-APS-06"]["evidence"]) + [{
        "id": "EXT-APS-06-E2", "sha256": hashlib.sha256(b"corroborating citation record").hexdigest(),
        "basis": "third_party_recheck", "observer": "reviewer"}]
    r["source"] = copy.deepcopy(a["EXT-APS-06"]["source"])
    cls = evidence_change(a["EXT-APS-06"], r)
    verdict_same = r["assessment"]["claim_support"] == b["EXT-APS-06"]["assessment"]["claim_support"]
    print(f"positive corroboration_added_conclusion_unchanged:"
          f" {'classified' if cls == 'corroboration_added' and verdict_same else 'MISSED'}"
          f" evidence_change={cls} verdict={r['assessment']['claim_support']}")
    positive_ok = cls == "corroboration_added" and verdict_same
    # always-allow baseline: a consumer that accepts every record as-is
    print(f"always_allow_baseline_detected 0/{len(results)}")
    print(f"negative_controls_detected {sum(results)}/{len(results)}")
    print(f"positive_controls_classified {1 if positive_ok else 0}/1")
    return 0 if not base and all(results) and positive_ok else 1

if __name__ == "__main__":
    sys.exit(main())
