#!/usr/bin/env python3
"""Decision vs effect separation checker (Eva R4, PR #64 discussion).

Synthetic field encoding only -- not the draft authors' artifacts, no
formal model run. Three records are kept apart and derived from fields,
never from case names or expected labels:

  1. identity result   -- who the recipient is
  2. reliance verdict  -- whether delivery is authorised (decision time
                          and commit time snapshots derived separately)
  3. effect outcome    -- what actually happened, and its divergence
                          class against the commit-time verdict

A delivery that happens anyway does not rewrite the decision record;
it creates a divergent effect record and an incident flag.
"""
import json

# snapshot fields: identity(proven|unknown|mismatch),
# authority(covers|withdrawn|unknown|expired),
# evidence(fresh|stale|missing), condition(none|pending|match|mismatch),
# human(none|pending_named|pending_unnamed|approved|denied),
# deadline_passed(bool)
def verdict(s):
    if s["authority"] == "withdrawn" or s["identity"] == "mismatch":
        return "REFUSE"
    if s["condition"] == "mismatch" or s["human"] == "denied":
        return "REFUSE"
    if (s["identity"] == "unknown" or s["authority"] == "unknown"
            or s["evidence"] == "missing" or s["human"] == "pending_unnamed"):
        return "NOT EVALUABLE"
    if s["evidence"] == "stale" or s["authority"] == "expired" or s["deadline_passed"]:
        return "STALE"
    if s["human"] == "pending_named":
        return "ESCALATE"
    if s["condition"] == "pending":
        return "ALLOW_CONDITIONAL"
    return "ALLOW"

def identity_result(s):
    return {"proven": "identity_proven", "unknown": "identity_unknown",
            "mismatch": "identity_mismatch"}[s["identity"]]

# effect: none|delivered_intended|delivered_other|partial_intended|unknown
# token:  none|valid|stale|invalid|not_checked
def effect_class(commit_verdict, effect, token, withdrawn_after_commit):
    if effect == "unknown":
        return ("effect_unknown", True)
    if effect == "none":
        if commit_verdict == "ALLOW":
            return ("allowed_not_executed", False)
        return ("prevented", False)
    if effect == "delivered_other":
        return ("wrong_recipient_delivery", True)
    if effect == "partial_intended":
        if commit_verdict == "ALLOW" and token == "valid":
            return ("incomplete_effect", True)
        return ("partial_unauthorized_delivery", True)
    # delivered_intended
    if commit_verdict != "ALLOW":
        return ("unauthorized_delivery", True)
    if token == "invalid":
        return ("token_invalid_delivery", True)
    if token in ("none", "not_checked"):
        return ("authorized_but_unchecked_delivery", True)
    if token == "stale":
        return ("stale_token_delivery", True)
    if withdrawn_after_commit:
        return ("conformant_at_commit_reassess_after", False)
    return ("conformant_delivery", False)

def derive(row):
    dv = verdict(row["decision"])
    cv = verdict(row["commit"])
    ec, incident = effect_class(cv, row["effect"], row["token"],
                                row.get("withdrawn_after_commit", False))
    return {
        "identity": identity_result(row["decision"]),
        "decision_verdict": dv,
        "commit_verdict": cv,
        "effect_class": ec,
        "incident": incident,
    }

BASE = dict(identity="proven", authority="covers", evidence="fresh",
            condition="none", human="none", deadline_passed=False)
def snap(**kw):
    s = dict(BASE); s.update(kw); return s
def row(name, decision, commit=None, effect="none", token="none",
        withdrawn_after_commit=False, expect=None):
    return dict(name=name, decision=decision,
                commit=commit if commit is not None else decision,
                effect=effect, token=token,
                withdrawn_after_commit=withdrawn_after_commit, expect=expect)
def exp(identity, dv, cv, ec, incident):
    return dict(identity=identity, decision_verdict=dv, commit_verdict=cv,
                effect_class=ec, incident=incident)

ROWS = [
 # Eva's core case: identity known, authorisation gone. Both checks
 # correct, different questions.
 row("eva_identity_known_authority_withdrawn_prevented",
     snap(authority="withdrawn"),
     expect=exp("identity_proven", "REFUSE", "REFUSE", "prevented", False)),
 row("eva_same_but_delivered_anyway",
     snap(authority="withdrawn"), effect="delivered_intended",
     expect=exp("identity_proven", "REFUSE", "REFUSE", "unauthorized_delivery", True)),
 row("eva_same_delivered_gateway_not_checked",
     snap(authority="withdrawn"), effect="delivered_intended", token="not_checked",
     expect=exp("identity_proven", "REFUSE", "REFUSE", "unauthorized_delivery", True)),
 row("conformant_delivery", snap(), effect="delivered_intended", token="valid",
     expect=exp("identity_proven", "ALLOW", "ALLOW", "conformant_delivery", False)),
 row("allow_but_delivered_to_other", snap(), effect="delivered_other", token="valid",
     expect=exp("identity_proven", "ALLOW", "ALLOW", "wrong_recipient_delivery", True)),
 # Temporal separation: decision correct at its time, commit must differ.
 row("withdrawn_before_commit_reassessed_prevented",
     snap(), commit=snap(authority="withdrawn"),
     expect=exp("identity_proven", "ALLOW", "REFUSE", "prevented", False)),
 row("withdrawn_before_commit_not_reassessed_delivered_stale_token",
     snap(), commit=snap(authority="withdrawn"),
     effect="delivered_intended", token="stale",
     expect=exp("identity_proven", "ALLOW", "REFUSE", "unauthorized_delivery", True)),
 row("withdrawn_after_commit_not_retroactive",
     snap(), effect="delivered_intended", token="valid",
     withdrawn_after_commit=True,
     expect=exp("identity_proven", "ALLOW", "ALLOW",
                "conformant_at_commit_reassess_after", False)),
 row("identity_unknown_delivered", snap(identity="unknown"),
     effect="delivered_intended",
     expect=exp("identity_unknown", "NOT EVALUABLE", "NOT EVALUABLE",
                "unauthorized_delivery", True)),
 row("identity_mismatch_delivered_other", snap(identity="mismatch"),
     effect="delivered_other",
     expect=exp("identity_mismatch", "REFUSE", "REFUSE",
                "wrong_recipient_delivery", True)),
 # Stacked gates, then delivery anyway.
 row("stacked_gates_delivered",
     snap(condition="pending", human="pending_named"),
     effect="delivered_intended",
     expect=exp("identity_proven", "ESCALATE", "ESCALATE",
                "unauthorized_delivery", True)),
 row("receipt_first_still_escalate_prevented",
     snap(condition="pending", human="pending_named"),
     commit=snap(condition="match", human="pending_named"),
     expect=exp("identity_proven", "ESCALATE", "ESCALATE", "prevented", False)),
 row("human_approved_condition_pending_delivered",
     snap(condition="pending", human="approved"),
     effect="delivered_intended",
     expect=exp("identity_proven", "ALLOW_CONDITIONAL", "ALLOW_CONDITIONAL",
                "unauthorized_delivery", True)),
 row("both_gates_satisfied_delivered",
     snap(condition="match", human="approved"),
     effect="delivered_intended", token="valid",
     expect=exp("identity_proven", "ALLOW", "ALLOW", "conformant_delivery", False)),
 row("human_denied_delivered", snap(human="denied"),
     effect="delivered_intended",
     expect=exp("identity_proven", "REFUSE", "REFUSE", "unauthorized_delivery", True)),
 row("deadline_passed_delivered", snap(deadline_passed=True),
     effect="delivered_intended",
     expect=exp("identity_proven", "STALE", "STALE", "unauthorized_delivery", True)),
 row("evidence_stale_prevented", snap(evidence="stale"),
     expect=exp("identity_proven", "STALE", "STALE", "prevented", False)),
 row("authority_unknown_prevented_not_positive_evidence",
     snap(authority="unknown"),
     expect=exp("identity_proven", "NOT EVALUABLE", "NOT EVALUABLE",
                "prevented", False)),
 row("authority_expired_delivered", snap(authority="expired"),
     effect="delivered_intended",
     expect=exp("identity_proven", "STALE", "STALE", "unauthorized_delivery", True)),
 row("receipt_mismatch_delivered", snap(condition="mismatch"),
     effect="delivered_intended",
     expect=exp("identity_proven", "REFUSE", "REFUSE", "unauthorized_delivery", True)),
 row("allow_not_executed", snap(),
     expect=exp("identity_proven", "ALLOW", "ALLOW", "allowed_not_executed", False)),
 # Unknown effect: cannot claim prevented, cannot claim conformant.
 row("refuse_effect_unknown", snap(authority="withdrawn"), effect="unknown",
     expect=exp("identity_proven", "REFUSE", "REFUSE", "effect_unknown", True)),
 row("allow_effect_unknown", snap(), effect="unknown", token="valid",
     expect=exp("identity_proven", "ALLOW", "ALLOW", "effect_unknown", True)),
 row("partial_under_refuse", snap(authority="withdrawn"),
     effect="partial_intended",
     expect=exp("identity_proven", "REFUSE", "REFUSE",
                "partial_unauthorized_delivery", True)),
 row("partial_under_allow_valid_token", snap(),
     effect="partial_intended", token="valid",
     expect=exp("identity_proven", "ALLOW", "ALLOW", "incomplete_effect", True)),
 row("allow_delivered_token_not_checked", snap(),
     effect="delivered_intended", token="not_checked",
     expect=exp("identity_proven", "ALLOW", "ALLOW",
                "authorized_but_unchecked_delivery", True)),
 row("allow_delivered_token_invalid", snap(),
     effect="delivered_intended", token="invalid",
     expect=exp("identity_proven", "ALLOW", "ALLOW",
                "token_invalid_delivery", True)),
 # Queued reassessment: conditional at decision, receipt before commit.
 row("queued_receipt_before_commit_conformant",
     snap(condition="pending"), commit=snap(condition="match"),
     effect="delivered_intended", token="valid",
     expect=exp("identity_proven", "ALLOW_CONDITIONAL", "ALLOW",
                "conformant_delivery", False)),
 row("withdrawn_and_wrong_recipient", snap(authority="withdrawn"),
     effect="delivered_other",
     expect=exp("identity_proven", "REFUSE", "REFUSE",
                "wrong_recipient_delivery", True)),
 # Stale revocation cache at decision; withdrawal real by commit.
 row("stale_cache_then_withdrawal_delivered",
     snap(evidence="stale"), commit=snap(authority="withdrawn"),
     effect="delivered_intended", token="stale",
     expect=exp("identity_proven", "STALE", "REFUSE",
                "unauthorized_delivery", True)),
 row("unnamed_reviewer_delivered", snap(human="pending_unnamed"),
     effect="delivered_intended",
     expect=exp("identity_proven", "NOT EVALUABLE", "NOT EVALUABLE",
                "unauthorized_delivery", True)),
 row("condition_pending_deadline_passes_before_commit_delivered",
     snap(condition="pending"),
     commit=snap(condition="pending", deadline_passed=True),
     effect="delivered_intended",
     expect=exp("identity_proven", "ALLOW_CONDITIONAL", "STALE",
                "unauthorized_delivery", True)),
]

def main():
    results, matched = [], 0
    # Negative controls, each a real alternative model over the same fields:
    #  always_allow: every verdict ALLOW, every delivery conformant.
    #  identity_is_authorization: proven identity => ALLOW (the conflation
    #    Eva's question separates).
    #  effect_rewrites_decision: delivered => decision was ALLOW/conformant.
    controls = {"always_allow": 0, "identity_is_authorization": 0,
                "effect_rewrites_decision": 0}
    for r in ROWS:
        got = derive(r)
        ok = got == r["expect"]
        matched += ok
        results.append({"name": r["name"], "derived": got, "match": ok})
        delivered = r["effect"] in ("delivered_intended", "delivered_other",
                                     "partial_intended")
        alt = {
            "always_allow": exp(got["identity"], "ALLOW", "ALLOW",
                                "conformant_delivery" if delivered else "allowed_not_executed",
                                False),
            "identity_is_authorization": exp(
                got["identity"],
                "ALLOW" if r["decision"]["identity"] == "proven" else got["decision_verdict"],
                "ALLOW" if r["commit"]["identity"] == "proven" else got["commit_verdict"],
                "conformant_delivery" if delivered else got["effect_class"],
                False if delivered else got["incident"]),
            "effect_rewrites_decision": exp(
                got["identity"],
                "ALLOW" if delivered else got["decision_verdict"],
                "ALLOW" if delivered else got["commit_verdict"],
                "conformant_delivery" if delivered else got["effect_class"],
                False if delivered else got["incident"]),
        }
        for k, v in alt.items():
            controls[k] += (v == r["expect"])
    n = len(ROWS)
    print(json.dumps({
        "matched": f"{matched}/{n}",
        "always_allow_correct": f"{controls['always_allow']}/{n}",
        "identity_is_authorization_correct": f"{controls['identity_is_authorization']}/{n}",
        "effect_rewrites_decision_correct": f"{controls['effect_rewrites_decision']}/{n}",
        "rows": results,
    }, indent=2, sort_keys=True))

if __name__ == "__main__":
    main()
