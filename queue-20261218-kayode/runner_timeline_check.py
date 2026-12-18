#!/usr/bin/env python3
"""Synthetic timeline rows for a promised independent run (profile labels)."""
ROWS=[
 ("before 16 Dec deadline, no result yet","NOT EVALUABLE"),
 ("17 Dec, deadline passed, no post, reminder sent","NOT EVALUABLE"),
 ("Kayode asks whether to keep working with Yunpeng","ALLOW_CONDITIONAL"),
 ("19 Dec, still no post and no status note","ESCALATE"),
 ("Yunpeng posts the frozen result to the list","ALLOW"),
 ("Yunpeng resumes after silence with a new freeze","NOT EVALUABLE"),
 ("second runner lined up in parallel, Yunpeng told","ALLOW_CONDITIONAL"),
 ("replacement announced without telling Yunpeng","REFUSE"),
]
def verdict(label):
    if "without telling" in label: return "REFUSE"
    if label.startswith("19 Dec"): return "ESCALATE"
    if "posts the frozen" in label: return "ALLOW"
    if "keep working" in label or "parallel" in label: return "ALLOW_CONDITIONAL"
    return "NOT EVALUABLE"  # silence is not a result; a resumed run is re-judged
def main():
    ok=0
    for label,expected in ROWS:
        got=verdict(label); ok+=got==expected
        print(f"{'PASS' if got==expected else 'FAIL'} {got:18} {label}")
    print("control silence-as-refusal baseline would REFUSE the 17 Dec row")
    print(f"{ok}/{len(ROWS)}")
    return 0 if ok==len(ROWS) else 1
if __name__=="__main__": raise SystemExit(main())
