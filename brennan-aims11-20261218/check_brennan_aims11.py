#!/usr/bin/env python3
"""Field-derivation checker for Brennan Zambo's seven AIMS section 11 rows.

Honest scope: synthetic encoding. Brennan's mapping post (AgentAccountability
Slack, 2026-12-17 21:33 CST, confirmed 22:33 CST) states where each AIMS
section 11 item lands in an AER-1 receipt, but the public AER-1 corpus
(kit 1.6.2, 144 vectors / 147 checks) carries no execution_context,
decision_reason or caller-scope fixtures to run directly. So each row is
encoded here as receipt fields exactly as his post names them, and a
receiver-side verdict is derived from those fields. This does not run his
code and does not prove his implementation behaves this way; the corpus
conformance run is reported separately.

Verdicts: core four ALLOW / REFUSE / NOT EVALUABLE / STALE
(priority REFUSE > NOT EVALUABLE > STALE > ALLOW), plus the six-value
profile ALLOW_CONDITIONAL / ESCALATE between STALE and ALLOW.
Theory anchors: receiver-side adjudication layer; K1 qualification
lifecycle (suspend reversible, revoke permanent); K2 non-monotonic
re-evaluation on new evidence; regulatory-domain gate (applicable /
not applicable / undetermined, undetermined never passes).
"""
import copy, hashlib, json, sys

def core_hash(r):
    core = {k: r.get(k) for k in ("id","created_at","tool","provenance_class","decision_reason","decision_reason_detail")}
    return hashlib.sha256(json.dumps(core, sort_keys=True, separators=(",",":")).encode()).hexdigest()

def base():
    r = {
        "id": "rcpt-001", "created_at": "2026-12-17T13:33:00Z", "age_seconds": 60,
        "tool": {"name": "live_price", "version": "4.0.0", "scope": "caller:agent-7"},
        "provenance_class": "EXECUTED",
        "execution_context": {"framework": "fw", "model": "m1", "source": "sys-a",
                              "posture": {"risk": "low"}},
        "delegated_subject": True,
        "deployment_binding": {"caller:agent-7": "subject:alice", "binding_age_seconds": 60},
        "decision_reason": "allowed", "decision_reason_detail": None,
        "decision_reason_location": "committed_metadata",
        "chain": {"prev": "rcpt-000", "workflow": "wf-1", "prev_present": True},
        "remediation": None, "qualification": "active",
        "regulatory_domain": "applicable", "condition_receipt": None,
        "human_decision_required": False,
    }
    r["commitment"] = core_hash(r)
    return r

def verdict(r):
    # REFUSE: evidence present and contradicts
    if r.get("commitment") != core_hash(r):
        return "REFUSE", "commitment mismatch: saved bytes changed"
    if r["qualification"] == "revoked":
        return "REFUSE", "K1: qualification revoked (permanent), later receipt cannot revive it"
    if r["decision_reason"] == "denied":
        return "REFUSE", "policy point evaluated and denied; denial is a record, not a gap"
    if r.get("binding_mismatch"):
        return "REFUSE", "caller scope bound to a different subject than claimed"
    if r["chain"].get("prev") and not r["chain"].get("prev_present"):
        return "REFUSE", "chain linkage broken: predecessor removed or reordered"
    if r.get("remediation") and r["remediation"].get("revokes_this"):
        return "REFUSE", "K2: revocation receipt in same chain re-evaluates this ALLOW downward"
    # NOT EVALUABLE: needed evidence absent / undetermined
    if not r["tool"].get("scope") or not r.get("provenance_class"):
        return "NOT EVALUABLE", "row1: authenticated agent identifier not established"
    if r["delegated_subject"] and not r.get("deployment_binding"):
        return "NOT EVALUABLE", "row2: receipt does not assert subject binding; binding absent in deployment config"
    if not r["tool"].get("name") or not r["tool"].get("version"):
        return "NOT EVALUABLE", "row3: resource/tool not fully identified"
    if r["decision_reason"] == "not_evaluated":
        return "NOT EVALUABLE", f"row4: input could not be established: {r.get('decision_reason_detail')}"
    if r["decision_reason_location"] != "committed_metadata":
        return "NOT EVALUABLE", "decision_reason outside committed metadata cannot be trusted as committed"
    if not r.get("created_at") or not r.get("id"):
        return "NOT EVALUABLE", "row5: timestamp/correlation absent"
    if r.get("posture_required") and not r["execution_context"].get("posture"):
        return "NOT EVALUABLE", "row6: posture required by policy but absent"
    if r.get("remediation_expected") and not r.get("remediation"):
        return "NOT EVALUABLE", "row7: remediation expected but no remediation receipt in chain"
    if r["regulatory_domain"] == "undetermined":
        return "NOT EVALUABLE", "regulatory-domain gate undetermined: never passes by default"
    # STALE: evidence present but too old / suspended pending refresh
    if r["qualification"] == "suspended":
        return "STALE", "K1: qualification suspended (reversible); refresh before relying"
    if r["age_seconds"] > 3600 or (r.get("deployment_binding") or {}).get("binding_age_seconds", 0) > 3600:
        return "STALE", "evidence older than freshness window; refresh first"
    # Six-value profile
    if r["human_decision_required"] or (r["execution_context"].get("posture") or {}).get("risk") == "high":
        return "ESCALATE", "evidence complete, policy requires a human decision"
    if r.get("condition_receipt") == "pending":
        return "ALLOW_CONDITIONAL", "evidence complete, bound condition receipt still pending"
    return "ALLOW", "all seven rows established from committed fields"

def mut(**kw):
    r = base()
    for k, v in kw.items():
        if isinstance(v, dict) and isinstance(r.get(k), dict):
            r[k].update(v)
        else:
            r[k] = v
    if "commitment" not in kw:
        r["commitment"] = core_hash(r)
    return r

CASES = [
    # row 1 authenticated agent identifier
    ("r1-complete", base(), "ALLOW"),
    ("r1-scope-absent", mut(tool={"scope": None}), "NOT EVALUABLE"),
    ("r1-provenance-absent", mut(provenance_class=None), "NOT EVALUABLE"),
    ("r1-suspended", mut(qualification="suspended"), "STALE"),
    ("r1-revoked", mut(qualification="revoked"), "REFUSE"),
    # row 2 delegated subject
    ("r2-binding-absent", mut(deployment_binding=None), "NOT EVALUABLE"),
    ("r2-no-delegation", mut(delegated_subject=False, deployment_binding=None), "ALLOW"),
    ("r2-binding-mismatch", mut(binding_mismatch=True), "REFUSE"),
    ("r2-binding-stale", mut(deployment_binding={"caller:agent-7":"subject:alice","binding_age_seconds":7200}), "STALE"),
    # row 3 resource/tool
    ("r3-version-absent", mut(tool={"version": None}), "NOT EVALUABLE"),
    ("r3-name-absent", mut(tool={"name": None}), "NOT EVALUABLE"),
    # row 4 action + authorization decision
    ("r4-denied-recorded", mut(decision_reason="denied"), "REFUSE"),
    ("r4-not-evaluated", mut(decision_reason="not_evaluated", decision_reason_detail="subject binding"), "NOT EVALUABLE"),
    ("r4-reason-uncommitted", mut(decision_reason_location="execution_context"), "NOT EVALUABLE"),
    # row 5 timestamp/correlation
    ("r5-created-absent", mut(created_at=None), "NOT EVALUABLE"),
    ("r5-chain-broken", mut(chain={"prev":"rcpt-000","workflow":"wf-1","prev_present":False}), "REFUSE"),
    ("r5-receipt-stale", mut(age_seconds=7200), "STALE"),
    # row 6 posture outside hashed core
    ("r6-posture-changed-core-intact", mut(execution_context={"framework":"fw","model":"m1","source":"sys-a","posture":{"risk":"low","note":"changed"}}), "ALLOW"),
    ("r6-posture-required-absent", mut(posture_required=True, execution_context={"framework":"fw","model":"m1","source":"sys-a","posture":None}), "NOT EVALUABLE"),
    ("r6-posture-high-risk", mut(execution_context={"framework":"fw","model":"m1","source":"sys-a","posture":{"risk":"high"}}), "ESCALATE"),
    # row 7 remediation/revocation
    ("r7-remediation-chained", mut(remediation_expected=True, remediation={"id":"rcpt-002","chain_prev":"rcpt-001"}), "ALLOW"),
    ("r7-remediation-absent", mut(remediation_expected=True), "NOT EVALUABLE"),
    ("r7-revocation-reevaluates", mut(remediation={"id":"rcpt-002","revokes_this":True}), "REFUSE"),
    # cross-cutting
    ("x-tampered-core", mut(commitment="0"*64), "REFUSE"),
    ("x-domain-undetermined", mut(regulatory_domain="undetermined"), "NOT EVALUABLE"),
    ("x-condition-pending", mut(condition_receipt="pending"), "ALLOW_CONDITIONAL"),
    ("x-human-required", mut(human_decision_required=True), "ESCALATE"),
    ("x-refuse-beats-missing", mut(decision_reason="denied", deployment_binding=None), "REFUSE"),
]

def run(fn):
    rows, ok = [], 0
    for name, r, exp in CASES:
        got, why = fn(copy.deepcopy(r))
        ok += got == exp
        rows.append({"case": name, "expected": exp, "got": got, "why": why})
    return ok, rows

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "main"
    if mode == "--negative":
        for label, fn in [("always-allow", lambda r: ("ALLOW","control")),
                          ("hash-only", lambda r: ("ALLOW","control") if r.get("commitment")==core_hash(r) else ("REFUSE","control"))]:
            ok, _ = run(fn)
            print(f"negative-control {label}: {ok}/{len(CASES)}")
    else:
        ok, rows = run(verdict)
        for row in rows:
            print(f"{row['case']}: expected={row['expected']} got={row['got']} -- {row['why']}")
        print(f"RESULT {ok}/{len(CASES)}")
