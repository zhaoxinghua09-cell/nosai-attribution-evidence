#!/usr/bin/env python3
"""Synthetic check for the one field Faruk said he did not model:
direction, alongside release_names_result.

Cases are constructed from the c01/c04/c07/c07b/c14/c15 descriptions
in the aikr-trust PR #21 thread (expected.json itself is Staford's;
this does not re-run his 16 cases). Our synthetic encoding only.
Rule under test: a release on a failed/undetermined check is
ALLOW_CONDITIONAL only when the grant itself names the check, the
result, AND the direction in which acting is permitted; a receiver
cannot mint a condition the grant does not contain (c01), standing
to say "measured" is checkable while truth is not (c14), and a gate
verdict is not actuation (c15).
"""
import json, sys

def verdict(r):
    if r["provenance"] == "forecast_signed_as_measured" and r["key_has_standing"]:
        return "ALLOW"      # c14: verifier sees standing, not truth -- the not-shown case
    if r["provenance"] == "forecast_signed_as_measured":
        return "REFUSE"     # key without standing claiming measured
    if r["check"] == "holds":
        return "ALLOW" if r["actuation"] else "ALLOW"   # c15: verdict stands, actuation separate
    # check failed or undetermined: release needs grant-named check+result+direction
    named = r["release_names_check"] and r["release_names_result"] and r["release_names_direction"]
    if r["grant_condition"] is None:
        return "NOT EVALUABLE"   # c01: no condition in the grant to release under
    if named and r["direction"] == r["grant_direction"]:
        return "ALLOW_CONDITIONAL"
    if named and r["direction"] != r["grant_direction"]:
        return "REFUSE"          # release named, but acting the other way
    return "NOT EVALUABLE"       # release under-specified

def c(**kw):
    d = dict(provenance="measured", key_has_standing=True, check="failed",
             actuation=True, grant_condition="release_on_fail",
             release_names_check=True, release_names_result=True,
             release_names_direction=True, direction="high", grant_direction="high")
    d.update(kw); return d

CASES = [
    ("f01 c07 shape: grant names check, result, direction; acting as named", c(), "ALLOW_CONDITIONAL"),
    ("f02 c07b shape: result not named in release", c(release_names_result=False), "NOT EVALUABLE"),
    ("f03 direction not named (the unmodelled field)", c(release_names_direction=False), "NOT EVALUABLE"),
    ("f04 direction named high, acting low", c(direction="low"), "REFUSE"),
    ("f05 c04 shape: undetermined, per-direction policy permits high only",
     c(check="undetermined"), "ALLOW_CONDITIONAL"),
    ("f06 c04 mirror: undetermined, acting low against policy",
     c(check="undetermined", direction="low"), "REFUSE"),
    ("f07 c01 shape: no condition in the grant at all", c(grant_condition=None), "NOT EVALUABLE"),
    ("f08 c14 shape: false measurement, key has standing", c(provenance="forecast_signed_as_measured", check="holds"), "ALLOW"),
    ("f09 c14 contrast: measured claim, key without standing",
     c(provenance="forecast_signed_as_measured", key_has_standing=False, check="holds"), "REFUSE"),
    ("f10 c15 shape: check holds, no actuation follows", c(check="holds", actuation=False), "ALLOW"),
    ("f11 hardest stack: failed check + no grant condition + wrong direction",
     c(grant_condition=None, direction="low"), "NOT EVALUABLE"),
    ("f12 check holds, everything named", c(check="holds"), "ALLOW"),
]

def main():
    neg = "--negative" in sys.argv
    rows, ok = [], 0
    for name, rec, want in CASES:
        got = "ALLOW" if neg else verdict(rec)
        ok += got == want
        rows.append({"case": name, "expected": want, "got": got, "match": got == want})
    print(json.dumps({"checker": "release-direction synthetic v1",
                      "matched": f"{ok}/{len(CASES)}", "rows": rows}, indent=1))
    return 0 if ok == len(CASES) else 1

if __name__ == "__main__":
    sys.exit(main())
