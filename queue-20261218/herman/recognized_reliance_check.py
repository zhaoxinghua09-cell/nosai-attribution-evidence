#!/usr/bin/env python3
"""Synthetic receiver-side check: recognition is not reliance.

Cases are constructed from the Recognized Entities v1.0 CR concepts
(recognized entity, recognized action, validity period) plus receiver
state the CR data model does not itself decide: status freshness,
suspension/reinstatement, regulatory-domain fit. This is our own
synthetic encoding, not a test of any implementation of the CR.
Verdicts: ALLOW / ALLOW_CONDITIONAL / REFUSE / NOT EVALUABLE / STALE.
Priority: REFUSE > NOT EVALUABLE > STALE > ALLOW_CONDITIONAL > ALLOW.
"""
import json, sys

def verdict(r):
    if r["recognizer_qualified"] is False: return "REFUSE"          # K1: recognizer has no standing
    if r["status"] == "revoked": return "REFUSE"                    # K1 terminal
    if r["action"] != r["recognized_action"]: return "REFUSE"       # scope mismatch
    if r["status"] == "suspended": return "REFUSE"                  # K1 reversible, not yet resumed
    if r["status"] == "unreachable": return "NOT EVALUABLE"         # missing evidence, not falsified
    if r["recognizer_qualified"] is None: return "NOT EVALUABLE"
    if r["domain_fit"] == "undetermined": return "NOT EVALUABLE"    # regulatory-domain gate, third value
    if r["domain_fit"] == "not_applicable": return "REFUSE"
    if r["expired"]: return "STALE"                                 # validUntil passed
    if r["status_age_days"] > r["status_max_age_days"]: return "STALE"
    if r["resumed_with_evidence"]: return "ALLOW_CONDITIONAL"       # K2: resumed, condition named
    return "ALLOW"

BASE = dict(recognizer_qualified=True, status="active", action="issue",
            recognized_action="issue", domain_fit="applicable",
            expired=False, status_age_days=1, status_max_age_days=30,
            resumed_with_evidence=False)
def c(**kw): d = dict(BASE); d.update(kw); return d

CASES = [
    ("h01 recognized, in scope, fresh status", c(), "ALLOW"),
    ("h02 recognized but validUntil passed", c(expired=True), "STALE"),
    ("h03 recognized, status list 90d old, limit 30d", c(status_age_days=90), "STALE"),
    ("h04 recognition revoked after issuance", c(status="revoked"), "REFUSE"),
    ("h05 recognition suspended, no resumption evidence", c(status="suspended"), "REFUSE"),
    ("h06 suspended then resumed with bound evidence (K2)", c(resumed_with_evidence=True), "ALLOW_CONDITIONAL"),
    ("h07 status endpoint unreachable", c(status="unreachable"), "NOT EVALUABLE"),
    ("h08 recognized to verify, relied on to issue", c(action="issue", recognized_action="verify"), "REFUSE"),
    ("h09 recognized in education, relied on in a regulated health gate, fit undetermined",
     c(domain_fit="undetermined"), "NOT EVALUABLE"),
    ("h10 domain gate says not applicable", c(domain_fit="not_applicable"), "REFUSE"),
    ("h11 recognizer itself has no standing in this domain", c(recognizer_qualified=False), "REFUSE"),
    ("h12 recognizer standing not shown", c(recognizer_qualified=None), "NOT EVALUABLE"),
    ("h13 hardest stack: resumed + stale status + undetermined domain",
     c(resumed_with_evidence=True, status_age_days=90, domain_fit="undetermined"), "NOT EVALUABLE"),
    ("h14 hardest stack: revoked + expired + unreachable wording",
     c(status="revoked", expired=True), "REFUSE"),
]

def main():
    neg = "--negative" in sys.argv
    rows, ok = [], 0
    for name, rec, want in CASES:
        got = "ALLOW" if neg else verdict(rec)   # always-allow negative control
        ok += got == want
        rows.append({"case": name, "expected": want, "got": got, "match": got == want})
    print(json.dumps({"checker": "recognized-reliance synthetic v1",
                      "matched": f"{ok}/{len(CASES)}", "rows": rows}, indent=1))
    return 0 if ok == len(CASES) else 1

if __name__ == "__main__":
    sys.exit(main())
