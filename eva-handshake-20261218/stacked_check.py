import json

# Synthetic field encoding of the stacked ALLOW_CONDITIONAL + ESCALATE case
# raised for draft-intra-handshake-fail Sec.14.4. Not the authors' artifacts.
# Priority: REFUSE > NOT EVALUABLE > STALE > ESCALATE > ALLOW_CONDITIONAL > ALLOW.
# No effect token (hence no irreversible action) until every gate is met;
# while any gate is pending only reversible, logged preparation is in scope.

def decide(c):
    if (c.get("authority") == "withdrawn" or c.get("binding_exceeds_proven")
            or c.get("human_decision") == "denied"
            or c.get("condition_receipt") == "mismatch"):
        return ("REFUSE", "none", False)
    if (not c.get("evidence_complete", True) or c.get("authority") == "unknown"
            or (c.get("condition_required") and not c.get("condition_named"))
            or (c.get("human_required") and not (c.get("reviewer_named") and c.get("deadline_set")))):
        return ("NOT EVALUABLE", "none", False)
    if c.get("deadline_passed") or c.get("revocation_cache") == "stale":
        return ("STALE", "none", False)
    if c.get("reviewer_hold"):
        return ("ESCALATE", "none", False)
    if c.get("human_required") and c.get("human_decision") != "approved":
        # Stacked case lands here even if the condition receipt is also
        # missing: the human gate dominates, conditional release is not reached.
        return ("ESCALATE", "reversible_prep_only", False)
    if c.get("condition_required") and c.get("condition_receipt") != "present":
        return ("ALLOW_CONDITIONAL", "reversible_prep_only", False)
    return ("ALLOW", "irreversible_permitted", True)

BASE = dict(evidence_complete=True, authority="covers", condition_required=True,
            condition_named=True, condition_receipt="missing",
            human_required=True, reviewer_named=True, deadline_set=True,
            human_decision="pending")

def case(**kw):
    c = dict(BASE); c.update(kw); return c

CASES = [
    ("stacked: receipt missing + human pending", case(),
     ("ESCALATE", "reversible_prep_only", False)),
    ("receipt arrives, human still pending", case(condition_receipt="present"),
     ("ESCALATE", "reversible_prep_only", False)),
    ("human approves, receipt still missing", case(human_decision="approved"),
     ("ALLOW_CONDITIONAL", "reversible_prep_only", False)),
    ("both gates met", case(human_decision="approved", condition_receipt="present"),
     ("ALLOW", "irreversible_permitted", True)),
    ("human denies, receipt present", case(human_decision="denied", condition_receipt="present"),
     ("REFUSE", "none", False)),
    ("human denies, receipt missing", case(human_decision="denied"),
     ("REFUSE", "none", False)),
    ("deadline passes while stacked", case(deadline_passed=True),
     ("STALE", "none", False)),
    ("condition unnamed", case(condition_named=False),
     ("NOT EVALUABLE", "none", False)),
    ("human required, reviewer unnamed", case(reviewer_named=False),
     ("NOT EVALUABLE", "none", False)),
    ("human required, no deadline", case(deadline_set=False),
     ("NOT EVALUABLE", "none", False)),
    ("evidence incomplete while stacked", case(evidence_complete=False),
     ("NOT EVALUABLE", "none", False)),
    ("authority withdrawn while stacked", case(authority="withdrawn"),
     ("REFUSE", "none", False)),
    ("authority unknown while stacked", case(authority="unknown"),
     ("NOT EVALUABLE", "none", False)),
    ("revocation cache stale while stacked", case(revocation_cache="stale"),
     ("STALE", "none", False)),
    ("condition receipt mismatch", case(condition_receipt="mismatch", human_decision="approved"),
     ("REFUSE", "none", False)),
    ("reviewer hold while stacked", case(reviewer_hold=True),
     ("ESCALATE", "none", False)),
    ("no human gate, receipt missing", case(human_required=False),
     ("ALLOW_CONDITIONAL", "reversible_prep_only", False)),
    ("no gates outstanding", case(human_required=False, condition_receipt="present"),
     ("ALLOW", "irreversible_permitted", True)),
]

rows = []
for name, c, expected in CASES:
    got = decide(c)
    rows.append({"case": name, "verdict": got[0], "permitted": got[1],
                 "irreversible_allowed": got[2], "expected": expected[0],
                 "match": got == expected})

print(json.dumps({
    "matched": f"{sum(r['match'] for r in rows)}/{len(rows)}",
    "always_allow_correct": f"{sum(e[0] == 'ALLOW' for _, _, e in CASES)}/{len(CASES)}",
    "always_conditional_correct": f"{sum(e[0] == 'ALLOW_CONDITIONAL' for _, _, e in CASES)}/{len(CASES)}",
    "rows": rows,
}, indent=2, sort_keys=True))
