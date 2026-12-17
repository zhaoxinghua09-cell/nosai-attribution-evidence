#!/usr/bin/env python3
"""Precision improves, original entitlement unchanged."""
import sys,copy
def assess(ev):
    if ev["considered"] is None: return "no_established_consideration"
    if ev["precision"]=="second" and ev["considered"]==ev["dispatch"]: return "consideration_established_timing_unresolved"
    return "before_dispatch" if ev["considered"]<ev["dispatch"] else "after_dispatch"
orig={"considered":100,"dispatch":100,"precision":"second"}
refined={"considered":99.4,"dispatch":100.0,"precision":"subsecond"}
snapshot=copy.deepcopy(orig)
rows=[(assess(orig),"consideration_established_timing_unresolved"),(assess(refined),"before_dispatch"),(orig==snapshot,True)]
ok=sum(a==e for a,e in rows)
print(f"precision-invariant: {ok}/{len(rows)}")
sys.exit(0 if ok==len(rows) else 1)
