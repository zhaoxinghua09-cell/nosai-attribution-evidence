#!/usr/bin/env python3
"""Synthetic transcription of the ordering-evidence rows in fg-tida-wg0/use-cases#33.

Not the original pilot code and not a conformance result. Each row is derived
from stated fields by receiver-side rules, priority:
REFUSE > NOT EVALUABLE > STALE > ALLOW.
A shared minute (14:30) with no sequence evidence is a tie, not an order.
The 30-minute freshness window is the local-test assumption Jewel flagged,
kept as a declared field rather than a requirement.
"""

# order: visible_before_commit | commit_before_visible | tie_unknown
# writer_qualified: status writer has standing to assert the status (K1)
CASES = [
    # name, fields, expected
    ("qualified invalidation visible before commit (pending)",
     dict(chain=True, qualified=True, invalidated=True,
          order="visible_before_commit", version_match=False,
          age=5, fresh=30), "REFUSE"),
    ("commit before invalidation became visible, version bound matches",
     dict(chain=True, qualified=True, invalidated=True,
          order="commit_before_visible", version_match=True,
          age=5, fresh=30), "ALLOW"),
    ("14:30 tie, no sequence evidence (pending)",
     dict(chain=True, qualified=True, invalidated=True,
          order="tie_unknown", version_match=False,
          age=5, fresh=30), "NOT EVALUABLE"),
    ("14:30 tie resolved by sequence: visible first",
     dict(chain=True, qualified=True, invalidated=True,
          order="visible_before_commit", version_match=False,
          age=5, fresh=30), "REFUSE"),
    ("14:30 tie resolved by sequence: commit first",
     dict(chain=True, qualified=True, invalidated=True,
          order="commit_before_visible", version_match=True,
          age=5, fresh=30), "ALLOW"),
    ("invalidation asserted by unqualified status writer only",
     dict(chain=True, qualified=False, invalidated=True,
          order="visible_before_commit", version_match=False,
          age=5, fresh=30), "NOT EVALUABLE"),
    ("no invalidation seen, status older than declared freshness bound",
     dict(chain=True, qualified=True, invalidated=False,
          order="commit_before_visible", version_match=True,
          age=45, fresh=30), "STALE"),
    ("grant-chain link missing, everything else clean",
     dict(chain=False, qualified=True, invalidated=False,
          order="commit_before_visible", version_match=True,
          age=5, fresh=30), "NOT EVALUABLE"),
    ("qualified invalidation visible first and status also past freshness bound",
     dict(chain=True, qualified=True, invalidated=True,
          order="visible_before_commit", version_match=False,
          age=45, fresh=30), "REFUSE"),
    ("already committed, later qualified evidence arrives after commit",
     dict(chain=True, qualified=True, invalidated=True,
          order="commit_before_visible", version_match=True,
          age=5, fresh=30, committed=True), "ALLOW"),
]


def verdict(f):
    # REFUSE: a qualified invalidation was visible to the receiver first.
    if f["qualified"] and f["invalidated"] and f["order"] == "visible_before_commit":
        return "REFUSE"
    # NOT EVALUABLE: the receiver cannot establish status or order.
    if not f["chain"]:
        return "NOT EVALUABLE"
    if f["invalidated"] and not f["qualified"]:
        return "NOT EVALUABLE"
    if f["invalidated"] and f["order"] == "tie_unknown":
        return "NOT EVALUABLE"
    # STALE: evaluable, but past the declared freshness bound.
    if f["age"] > f["fresh"]:
        return "STALE"
    return "ALLOW"


def main():
    passed = 0
    baseline_wrong = 0
    for name, fields, expected in CASES:
        got = verdict(fields)
        ok = got == expected
        passed += ok
        baseline_wrong += expected != "ALLOW"  # always-ALLOW control
        note = ""
        if fields.get("committed"):
            # Non-monotonic reassessment: later evidence governs later acts
            # and review; it does not restate the verdict at commit.
            later = verdict({**fields, "order": "visible_before_commit",
                             "version_match": False})
            note = f"  [at-commit preserved; reassessment for later acts: {later}]"
        print(f"{'PASS' if ok else 'FAIL'}  {got:<14} {name}{note}")
    print(f"always-ALLOW baseline wrong on {baseline_wrong}/{len(CASES)} rows")
    print(f"{passed}/{len(CASES)}")
    return 0 if passed == len(CASES) else 1


if __name__ == "__main__":
    raise SystemExit(main())
