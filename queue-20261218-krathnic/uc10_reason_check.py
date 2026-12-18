#!/usr/bin/env python3
"""Synthetic UC-10 receiver rows, verdict derived from record fields only.

Fields: link_state (present/missing/unknown), digest_resolves
(True/False/None), revision_match (True/False/None), author_state
(ok/absent/contradiction), versioned (bool), format_observable (bool).
Labels are display text and never enter verdict(). This encodes our
receiver reading of the reason codes; it is not the WG corpus.
Priority: REFUSE > NOT EVALUABLE > STALE > ALLOW.
"""
BASE = dict(link_state="present", digest_resolves=True, revision_match=True,
            author_state="ok", versioned=True, format_observable=True)
def row(label, expected, **over):
    f = dict(BASE); f.update(over); return (label, f, expected)
ROWS = [
 row("review bound to current revision", "ALLOW"),
 row("review_link_missing", "NOT EVALUABLE", link_state="missing", digest_resolves=None, revision_match=None),
 row("link_reason_unknown", "NOT EVALUABLE", link_state="unknown", digest_resolves=None, revision_match=None),
 row("attestation digest cannot be resolved", "NOT EVALUABLE", digest_resolves=False, revision_match=None),
 row("review_stale_for_revision", "STALE", revision_match=False),
 row("unverified_unversioned", "NOT EVALUABLE", versioned=False),
 row("unobservable_format_gap", "NOT EVALUABLE", format_observable=False),
 row("authorship_gap", "NOT EVALUABLE", author_state="absent"),
 row("author contradiction", "REFUSE", author_state="contradiction"),
 row("missing link stacked with stale revision", "NOT EVALUABLE", link_state="missing", revision_match=False),
 row("contradiction stacked with missing link", "REFUSE", author_state="contradiction", link_state="missing"),
 row("stale revision stacked with authorship gap", "NOT EVALUABLE", revision_match=False, author_state="absent"),
]
def verdict(f):
    if f["author_state"] == "contradiction":
        return "REFUSE"
    if (f["link_state"] != "present" or f["digest_resolves"] is not True
            or f["revision_match"] is None or f["author_state"] != "ok"
            or not f["versioned"] or not f["format_observable"]):
        return "NOT EVALUABLE"  # missing/unresolved is not stale, not failed
    if f["revision_match"] is False:
        return "STALE"
    return "ALLOW"
def mutations():
    """Flip one field at a time from the ALLOW row; verdict must move."""
    cases = [
        (dict(link_state="missing"), "NOT EVALUABLE"),
        (dict(digest_resolves=False), "NOT EVALUABLE"),
        (dict(revision_match=False), "STALE"),
        (dict(author_state="absent"), "NOT EVALUABLE"),
        (dict(author_state="contradiction"), "REFUSE"),
        (dict(versioned=False), "NOT EVALUABLE"),
        (dict(format_observable=False), "NOT EVALUABLE"),
    ]
    ok = 0
    for over, expected in cases:
        f = dict(BASE); f.update(over)
        got = verdict(f); ok += got == expected
        print(f"mutation {over} -> {got} (expected {expected})")
    return ok, len(cases)
def main():
    ok = 0
    for label, f, expected in ROWS:
        got = verdict(f); ok += got == expected
        print(f"{'PASS' if got==expected else 'FAIL'} {got:14} {label} fields={f}")
    print("control missing-as-failed baseline would REFUSE the review_link_missing row; field verdict is NOT EVALUABLE")
    mok, mtot = mutations()
    print(f"mutations {mok}/{mtot}")
    print(f"{ok}/{len(ROWS)}")
    return 0 if ok == len(ROWS) and mok == mtot else 1
if __name__ == "__main__":
    raise SystemExit(main())
