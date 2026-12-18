#!/usr/bin/env python3
"""Synthetic receiver rows for UC-10 reason codes (not the WG corpus)."""
ROWS = [
 ("review bound to current revision digest","ALLOW"),
 ("review_link_missing","NOT EVALUABLE"),
 ("link_reason_unknown","NOT EVALUABLE"),
 ("review attestation digest cannot be resolved by receiver","NOT EVALUABLE"),
 ("review_stale_for_revision: digest resolves, older revision","STALE"),
 ("unverified_unversioned","NOT EVALUABLE"),
 ("unobservable_format_gap","NOT EVALUABLE"),
 ("authorship_gap: author field absent, no contradiction","NOT EVALUABLE"),
 ("authorship contradiction: claimed author disowns record","REFUSE"),
 ("missing link stacked with a stale claim","NOT EVALUABLE"),
]
def verdict(label):
    if "disowns" in label: return "REFUSE"
    if "current revision" in label: return "ALLOW"
    if label.startswith("review_stale_for_revision"): return "STALE"
    return "NOT EVALUABLE"  # unresolved or missing is not stale, not failed
def main():
    ok=0
    for label, expected in ROWS:
        got=verdict(label); ok+=got==expected
        print(f"{'PASS' if got==expected else 'FAIL'} {got:14} {label}")
    print("control missing-as-failed baseline would REFUSE the review_link_missing row")
    print(f"{ok}/{len(ROWS)}")
    return 0 if ok==len(ROWS) else 1
if __name__=="__main__": raise SystemExit(main())
