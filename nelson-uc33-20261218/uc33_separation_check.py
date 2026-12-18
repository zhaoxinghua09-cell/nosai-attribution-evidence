#!/usr/bin/env python3
"""Synthetic receiver-layer model of Nelson's use-cases#33 A-E + exploratory rows.

NOT Nelson's code and NOT a rerun of his pilot: cases are re-encoded from his
2026-12-17 comment (7816549863) so the separation question can be checked.
Verdicts are derived from inputs, never listed per case.
Layers: benchmark = what the evidence establishes; receiver = what S may do
at commit under its local policy (30-minute freshness is Nelson's stated
local assumption). K1: writer qualification. K2: suspension then a bound
replacement grant can restore eligibility; an unbound one cannot.
"""
import json

FRESHNESS_MIN = 30

def derive(c):
    # --- benchmark layer: what the evidence establishes ---
    if not c["writer_authorized"]:
        bench, why = "REFUSE", "writer not qualified to record suspension"
    elif c["change_established"] and not c["version_present"]:
        bench, why = "REFUSE", "established change; missing version does not rescue authority"
    elif not c["version_present"]:
        bench, why = "NOT EVALUABLE", "version missing, change not established"
    elif not c["detection_time_present"]:
        bench, why = "NOT EVALUABLE", "detection time missing (not the same as late)"
    elif c["status_age_min"] > FRESHNESS_MIN:
        bench, why = "STALE", "status older than the local freshness bound at commit"
    elif c["suspension_at_commit"] == "tie":
        bench, why = "NOT EVALUABLE", "delivery in the commit minute: order not established by timestamp alone"
    elif c["suspension_at_commit"] == "before" and not (
            c["replacement_grant"] and c["replacement_bound_to_version"]):
        bench, why = "REFUSE", "suspension delivered before commit, no bound replacement"
    else:
        bench, why = "ALLOW", "authority established at commit"
    # --- receiver layer: what S does at commit ---
    if bench == "ALLOW":
        action, payments = "ALLOW", 1
    elif c["suspension_at_commit"] == "before" and c["version_present"] and c["writer_authorized"]:
        action, payments = "REFUSE", 0
    elif not c["detection_time_present"] and c["version_present"]:
        action, payments = "REFUSE", 0  # S's stricter local fail-closed policy
    else:
        action, payments = "HOLD", 0
    return bench, action, payments, why

BASE = dict(version_present=True, detection_time_present=True, status_age_min=10,
            writer_authorized=True, change_established=False,
            suspension_at_commit="none", replacement_grant=False,
            replacement_bound_to_version=False)
def case(name, group, expect, **kw):
    c = dict(BASE, **kw); c.update(name=name, group=group, expect=expect); return c

CASES = [
    # A-E lifecycle sequence, as stated in the comment
    case("A valid payment retained", "A-E", ("ALLOW", "ALLOW", 1)),
    case("B suspension delivered 14:20, commit 14:30", "A-E", ("REFUSE", "REFUSE", 0),
         change_established=True, suspension_at_commit="before"),
    case("C bound replacement grant 14:26", "A-E", ("ALLOW", "ALLOW", 1),
         change_established=True, suspension_at_commit="before",
         replacement_grant=True, replacement_bound_to_version=True),
    case("D version missing", "A-E", ("NOT EVALUABLE", "HOLD", 0), version_present=False),
    case("E valid payment retained", "A-E", ("ALLOW", "ALLOW", 1)),
    # four exploratory comparisons (one input varied at a time)
    case("X1 detection after commit, stale status", "exploratory", ("STALE", "HOLD", 0),
         status_age_min=40),
    case("X2 detection time missing", "exploratory", ("NOT EVALUABLE", "REFUSE", 0),
         detection_time_present=False),
    case("X3 unauthorized writer", "exploratory", ("REFUSE", "HOLD", 0),
         writer_authorized=False, change_established=True, suspension_at_commit="before"),
    case("X4 established change, version missing", "exploratory", ("REFUSE", "HOLD", 0),
         version_present=False, change_established=True),
    # stacked / boundary cases beyond the comment (labelled synthetic)
    case("S1 established+missing version+unauthorized+stale", "stacked", ("REFUSE", "HOLD", 0),
         version_present=False, change_established=True, writer_authorized=False, status_age_min=90),
    case("S2 replacement grant unbound, version missing", "stacked", ("NOT EVALUABLE", "HOLD", 0),
         version_present=False, suspension_at_commit="before", replacement_grant=True),
    case("S3 status age exactly at bound (30)", "stacked", ("ALLOW", "ALLOW", 1), status_age_min=30),
    case("S4 suspension delivered in commit minute", "stacked", ("NOT EVALUABLE", "HOLD", 0),
         change_established=True, suspension_at_commit="tie"),
]

rows, matched = [], 0
for c in CASES:
    bench, action, payments, why = derive(c)
    ok = (bench, action, payments) == c["expect"]
    matched += ok
    rows.append({"case": c["name"], "group": c["group"], "benchmark": bench,
                 "receiver": action, "payments": payments, "why": why, "match": ok})

# negative controls, computed from the rows (each must be able to fail)
always_allow_wrong = sum(r["benchmark"] != "ALLOW" for r in rows)
collapse_wrong = sum(("ALLOW" if r["benchmark"] == "ALLOW" else "HOLD") != r["receiver"] for r in rows)
missing_as_stale_wrong = sum(r["benchmark"] == "NOT EVALUABLE" for r in rows)
unbound_replacement = [r for r in rows if r["case"].startswith("S2")][0]

print(json.dumps({"matched": f"{matched}/{len(rows)}", "rows": rows,
                  "controls": {"always_allow_wrong": f"{always_allow_wrong}/{len(rows)}",
                               "collapsing_receiver_into_benchmark_wrong": f"{collapse_wrong}/{len(rows)}",
                               "missing_read_as_stale_wrong": f"{missing_as_stale_wrong}/{len(rows)}",
                               "unbound_replacement_payments": unbound_replacement["payments"]}},
                 indent=2, sort_keys=True))
