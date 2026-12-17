#!/usr/bin/env python3
"""UC71 authority-age mapping checker (derived verdicts, no pre-assigned rows).

Each case is a set of inputs about one action. The verdict is computed from
those inputs: which bound applies to this action, how old the authority
answer is, whether revocation is known, whether the source was asked and
answered, and whether any condition / human escalation is fully named.
Priority: REFUSE > NOT_EVALUABLE > STALE > ESCALATE > ALLOW_CONDITIONAL > ALLOW.
Synthetic mapping cases over the UC71 accept/release split; not adoption.
"""
import json

DAY = 86400

def verdict(c):
    # Known revocation refuses regardless of freshness.
    if c.get("revocation_known"):
        return "REFUSE", "revocation_known_at_decision"
    # Missing evidence: never asked and asked-with-no-answer stay distinct.
    if not c.get("asked", True):
        return "NOT_EVALUABLE", "never_asked"
    if not c.get("answered", True):
        return "NOT_EVALUABLE", "asked_no_answer"
    if c.get("second_source_unreachable"):
        return "NOT_EVALUABLE", "second_source_unreachable"
    # A condition without a named recourse or deadline cannot be relied on.
    if c.get("condition") and not c.get("recourse_named", True):
        return "NOT_EVALUABLE", "condition_without_named_recourse"
    if c.get("condition") and not c.get("condition_deadline"):
        return "NOT_EVALUABLE", "condition_without_deadline"
    # Escalation needs a named role and deadline, else it is not evaluable.
    if c.get("human_required") and not (c.get("escalation_role") and c.get("escalation_deadline")):
        return "NOT_EVALUABLE", "escalation_without_role_or_deadline"
    # Age is judged against this action's own bound, never an inherited one.
    if c["answer_age_s"] > c["bound_s"]:
        return "STALE", "answer_older_than_action_bound"
    if c.get("human_required"):
        return "ESCALATE", "policy_reserves_for_named_person"
    if c.get("condition"):
        return "ALLOW_CONDITIONAL", "bound_to_named_condition"
    return "ALLOW", "fresh_complete_within_bound"

CASES = [
    # name, inputs, expected verdict (expectation only; verdict is derived)
    ("accept_29d_within_30d_followup_owed",
     dict(action="accept", answer_age_s=29*DAY, bound_s=30*DAY,
          condition="followup_answer", recourse_named=True, condition_deadline="reporting_period"),
     "ALLOW_CONDITIONAL"),
    ("release_same_answer_29d_over_300s",
     dict(action="release", answer_age_s=29*DAY, bound_s=300),
     "STALE"),
    ("release_fresh_60s_within_300s",
     dict(action="release", answer_age_s=60, bound_s=300),
     "ALLOW"),
    ("release_fresh_but_revocation_known",
     dict(action="release", answer_age_s=60, bound_s=300, revocation_known=True),
     "REFUSE"),
    ("release_never_asked",
     dict(action="release", answer_age_s=0, bound_s=300, asked=False, answered=False),
     "NOT_EVALUABLE"),
    ("release_asked_no_answer",
     dict(action="release", answer_age_s=0, bound_s=300, asked=True, answered=False),
     "NOT_EVALUABLE"),
    ("reversible_recourse_named_condition_deadline",
     dict(action="accept", answer_age_s=3600, bound_s=30*DAY,
          condition="withhold_if_revoked", recourse_named=True, condition_deadline="30d"),
     "ALLOW_CONDITIONAL"),
    ("reversible_recourse_unnamed",
     dict(action="accept", answer_age_s=3600, bound_s=30*DAY,
          condition="withhold_if_revoked", recourse_named=False, condition_deadline="30d"),
     "NOT_EVALUABLE"),
    ("condition_without_deadline",
     dict(action="accept", answer_age_s=3600, bound_s=30*DAY,
          condition="followup_answer", recourse_named=True),
     "NOT_EVALUABLE"),
    ("fresh_complete_human_reserved_named",
     dict(action="release", answer_age_s=60, bound_s=300, human_required=True,
          escalation_role="treasury_officer", escalation_deadline="4h"),
     "ESCALATE"),
    ("fresh_complete_human_reserved_unnamed",
     dict(action="release", answer_age_s=60, bound_s=300, human_required=True),
     "NOT_EVALUABLE"),
    ("stale_and_revocation_known_refuse_wins",
     dict(action="release", answer_age_s=29*DAY, bound_s=300, revocation_known=True),
     "REFUSE"),
    ("stale_and_second_source_unreachable_ne_wins",
     dict(action="release", answer_age_s=29*DAY, bound_s=300, second_source_unreachable=True),
     "NOT_EVALUABLE"),
    ("accept_at_exact_bound_with_followup",
     dict(action="accept", answer_age_s=30*DAY, bound_s=30*DAY,
          condition="followup_answer", recourse_named=True, condition_deadline="reporting_period"),
     "ALLOW_CONDITIONAL"),
]

rows = []
for name, inputs, expected in CASES:
    got, reason = verdict(inputs)
    rows.append({"case": name, "verdict": got, "reason": reason,
                 "expected": expected, "match": got == expected})

# Negative controls, computed from the same rows.
always_allow_wrong = sum(1 for r in rows if r["expected"] != "ALLOW")
# Inherit-bound variant: judge the release case against the 30d accept bound.
inherit = verdict(dict(action="release", answer_age_s=29*DAY, bound_s=30*DAY))[0]
# Mutations: crossing the bound, and adding revocation, must move the verdict.
fresh = verdict(dict(action="release", answer_age_s=60, bound_s=300))[0]
crossed = verdict(dict(action="release", answer_age_s=301, bound_s=300))[0]
revoked = verdict(dict(action="release", answer_age_s=60, bound_s=300, revocation_known=True))[0]

out = {
    "matched": f"{sum(r['match'] for r in rows)}/{len(rows)}",
    "rows": rows,
    "controls": {
        "always_allow_wrong_on": f"{always_allow_wrong}/{len(rows)}",
        "inherit_accept_bound_gives": inherit + " (wrong for release; own bound gives STALE)",
        "mutation_age_crossing_bound": f"{fresh} -> {crossed}",
        "mutation_revocation_added": f"{fresh} -> {revoked}",
        "never_asked_vs_no_answer_reasons_distinct":
            rows[4]["reason"] != rows[5]["reason"],
    },
}
print(json.dumps(out, indent=2, sort_keys=True))
assert all(r["match"] for r in rows)
assert inherit == "ALLOW" and crossed == "STALE" and revoked == "REFUSE"
