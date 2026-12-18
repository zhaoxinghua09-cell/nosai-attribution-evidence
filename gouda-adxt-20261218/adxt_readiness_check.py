"""Rows for Gouda's ADXT questions (themes #62, 2026-12-17).
Verdict is derived from the row fields, never pre-assigned."""
PRIORITY = ["REFUSE", "NOT EVALUABLE", "STALE", "ESCALATE", "ALLOW_CONDITIONAL", "ALLOW"]

def decide(r):
    if r.get("revoked") or r.get("identity_mismatch"):
        return "REFUSE"
    if not r.get("evidence_complete") or not r.get("owner_named") or not r.get("authority_named"):
        return "NOT EVALUABLE"
    if r.get("evidence_age_s", 0) > r.get("max_age_s", 0):
        return "STALE"
    if r.get("policy_requires_human"):
        if not (r.get("escalation_role") and r.get("escalation_deadline")):
            return "NOT EVALUABLE"
        return "ESCALATE"
    if r.get("condition"):
        return "ALLOW_CONDITIONAL" if r.get("condition_receipt") else "NOT EVALUABLE"
    return "ALLOW"

ROWS = [
    ("complete fresh evidence, owner+authority named", dict(evidence_complete=1, owner_named=1, authority_named=1, evidence_age_s=60, max_age_s=3600), "ALLOW"),
    ("incomplete cross-border evidence", dict(evidence_complete=0, owner_named=1, authority_named=1), "NOT EVALUABLE"),
    ("no named owner for unresolved evidence", dict(evidence_complete=1, owner_named=0, authority_named=1), "NOT EVALUABLE"),
    ("delayed evidence past its bound", dict(evidence_complete=1, owner_named=1, authority_named=1, evidence_age_s=7200, max_age_s=3600), "STALE"),
    ("complete evidence, policy wants a human, role+deadline named", dict(evidence_complete=1, owner_named=1, authority_named=1, evidence_age_s=60, max_age_s=3600, policy_requires_human=1, escalation_role="duty officer", escalation_deadline="4h"), "ESCALATE"),
    ("human required but no role/deadline (negative)", dict(evidence_complete=1, owner_named=1, authority_named=1, evidence_age_s=60, max_age_s=3600, policy_requires_human=1), "NOT EVALUABLE"),
    ("restricted interaction, condition receipt present", dict(evidence_complete=1, owner_named=1, authority_named=1, evidence_age_s=60, max_age_s=3600, condition="read-only", condition_receipt="rcpt-1"), "ALLOW_CONDITIONAL"),
    ("restricted interaction, no receipt (negative)", dict(evidence_complete=1, owner_named=1, authority_named=1, evidence_age_s=60, max_age_s=3600, condition="read-only"), "NOT EVALUABLE"),
    ("revoked delegation (negative)", dict(evidence_complete=1, owner_named=1, authority_named=1, revoked=1), "REFUSE"),
    ("always-ALLOW baseline would pass the incomplete row (control)", dict(evidence_complete=0, owner_named=1, authority_named=1), "NOT EVALUABLE"),
]
if __name__ == "__main__":
    ok = 0
    for name, row, want in ROWS:
        got = decide(row); ok += got == want
        print(f"{'PASS' if got==want else 'FAIL'}  {got:18s} {name}")
    print(f"{ok}/{len(ROWS)}")
