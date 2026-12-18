#!/usr/bin/env python3
"""Synthetic receiver-side check for salted-address report verdicts.

Digest cases use the exact ASCII payloads from the uor-addr PR #39
discussion (recomputed here with hashlib.sha256 on canonical bytes;
valid for these ASCII payloads, not a general RFC 8785 claim).
Report-state cases are our synthetic encoding of the reporting
pattern: what a receiver may conclude from what the report states.
"""
import hashlib, json, sys

def digest(payload): return hashlib.sha256(payload.encode()).hexdigest()
SALT = "9f3a1c0b5d7e42a8c41e07b3d5a6f812"
SALTED = digest('{"payee":"Alice","salt":"%s"}' % SALT)

def verdict(r):
    # report misstates its own method: says unsalted, digest is the salted one
    if r["salted_field"] is False and r["digest"] == SALTED: return "REFUSE"
    # salt supplied and digest recomputes / does not
    if r["salt_supplied"] is True:
        return "ALLOW" if digest('{"payee":"Alice","salt":"%s"}' % r["salt"]) == r["digest"] else "REFUSE"
    # salt withheld or salted-ness not stated: cannot evaluate, never a failed check
    if r["salt_supplied"] is False: return "NOT EVALUABLE"
    if r["salted_field"] is None: return "NOT EVALUABLE"
    if r["report_age_days"] > r["freshness_days"]: return "STALE"
    return "NOT EVALUABLE"

def c(**kw):
    d = dict(salted_field=True, salt_supplied=True, salt=SALT, digest=SALTED,
             report_age_days=1, freshness_days=30); d.update(kw); return d

CASES = [
    ("u01 correct salt disclosed, digest recomputes", c(), "ALLOW"),
    ("u02 wrong salt disclosed (00)", c(salt="00"), "REFUSE"),
    ("u03 salt withheld, holder named", c(salt_supplied=False, salt=None), "NOT EVALUABLE"),
    ("u04 report never states whether a salt was supplied",
     c(salted_field=None, salt_supplied=None, salt=None), "NOT EVALUABLE"),
    ("u05 report says unsalted, digest is the salted digest",
     c(salted_field=False, salt_supplied=None, salt=None), "REFUSE"),
    ("u06 empty-string salt disclosed as if it were a salt", c(salt=""), "REFUSE"),
    ("u07 case-changed payee, same salt", c(digest=digest('{"payee":"alice","salt":"%s"}' % SALT)), "REFUSE"),
    ("u08 trailing-space payee, same salt", c(digest=digest('{"payee":"Alice ","salt":"%s"}' % SALT)), "REFUSE"),
    ("u09 K2 re-evaluation: u03 after later salt disclosure, correct", c(), "ALLOW"),
    ("u10 K2 re-evaluation: u03 after later disclosure, wrong salt", c(salt="00"), "REFUSE"),
]

def main():
    neg = "--negative" in sys.argv
    rows, ok = [], 0
    for name, rec, want in CASES:
        got = "ALLOW" if neg else verdict(rec)
        ok += got == want
        rows.append({"case": name, "expected": want, "got": got, "match": got == want})
    print(json.dumps({"checker": "salt-report synthetic v1", "salted_digest": SALTED,
                      "matched": f"{ok}/{len(CASES)}", "rows": rows}, indent=1))
    return 0 if ok == len(CASES) else 1

if __name__ == "__main__":
    sys.exit(main())
