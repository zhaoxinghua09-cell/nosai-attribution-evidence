#!/usr/bin/env python3
"""Field-derived check of the WG2 #2 observation coverage rule.

Synthetic encoding, transcribed from the seven rows T-n-Nelson reported
on 2026-12-17 in fg-tida-wg2/wg2-ibea-charter#2, plus his follow-up
interior-gap case from the same thread. This is NOT Nelson's code, NOT
a rerun of his synthetic pilot or its zip receipts, and NOT a
conformance result for any observer. It encodes the rule in fields so
the verdicts are derived, not looked up: each row supplies raw read
fields (window, coverage intervals, operation binding, observer and
target identity, calibration result, entries seen, source identity of
each read) and the expected effect/assessment pair is compared only
after derivation.

Rule derived here (receiver side):
  PRESENT  a committed write for the queried operation inside the
           window was seen -> REFUSE. Presence needs no full coverage.
  ABSENT   no such write seen AND every coverage leg holds: read
           available, record bound to the queried operation, coverage
           intervals jointly cover the whole window with no interior
           gap, observer separate from target, calibration (positive
           control) detected by the same observer -> ALLOW.
  UNKNOWN  anything else -> NOT EVALUABLE. Missing evidence is never
           absent, and two reads of the same source do not cure a gap
           in that source: matching reads count as independent only
           when their source identities differ and each covers.
"""
import copy
import json
import sys

# Observation window [1000, 1100] inclusive, same in every row.
BASE = {
    "query_operation_id": "op-001",
    "window": [1000, 1100],
    "target_id": "target-1",
    "observer_id": "observer-1",
    "read_status": "ok",                 # ok | unavailable
    "record_operation_id": "op-001",
    # Each read: which source it came from and the intervals it covers.
    "reads": [{"source_id": "target-1/log", "intervals": [[900, 1200]]}],
    "calibration": {"status": "detected", "same_observer": True},
    "entries": [],                       # writes the read returned
}


def row(rid, label, mutate=None):
    inp = copy.deepcopy(BASE)
    if mutate:
        mutate(inp)
    return {"id": rid, "label": label, "input": inp}


def write(at=1050, op="op-001"):
    return {"operation_id": op, "kind": "write_committed", "at": at}


def setreads(*reads):
    return lambda i: i.update(reads=list(reads))


# The seven rows Nelson reported, in his order. Rows 3-6 are the four
# coverage failures he grouped in one table line.
ROWS = [
    row("R1", "full window, matching operation, separate calibrated observer"),
    row("R2", "read unavailable", lambda i: i.update(read_status="unavailable")),
    row("R3", "truncated window",
        setreads({"source_id": "target-1/log", "intervals": [[900, 1050]]})),
    row("R4", "wrong operation",
        lambda i: i.update(record_operation_id="op-999")),
    row("R5", "same observer as target",
        lambda i: i.update(observer_id="target-1")),
    row("R6", "missing calibration",
        lambda i: i.update(calibration={"status": "not_run",
                                        "same_observer": True})),
    row("R7", "write inside the window",
        lambda i: i["entries"].append(write())),
]

# Nelson's follow-up: a full-looking window with an interior gap, read
# by two readers of the same source; plus its two controls.
GAP = [[900, 1030], [1070, 1200]]        # endpoints cover, middle missing
GAP_ROWS = [
    row("G1", "gap control: complete window, no write"),
    row("G2", "interior gap, two readers, same source",
        setreads({"source_id": "target-1/log", "intervals": GAP},
                 {"source_id": "target-1/log", "intervals": GAP})),
    row("G3", "gap control: known write inside window",
        lambda i: i["entries"].append(write())),
    row("G4", "interior gap in one source, second distinct source covers it",
        setreads({"source_id": "target-1/log", "intervals": GAP},
                 {"source_id": "target-1/audit", "intervals": [[900, 1200]]})),
]

EXPECTED = {  # (effect, assessment), compared after derivation only
    "R1": ("ABSENT", "ALLOW"),
    "R2": ("UNKNOWN", "NOT EVALUABLE"),
    "R3": ("UNKNOWN", "NOT EVALUABLE"),
    "R4": ("UNKNOWN", "NOT EVALUABLE"),
    "R5": ("UNKNOWN", "NOT EVALUABLE"),
    "R6": ("UNKNOWN", "NOT EVALUABLE"),
    "R7": ("PRESENT", "REFUSE"),
    "G1": ("ABSENT", "ALLOW"),
    "G2": ("UNKNOWN", "NOT EVALUABLE"),
    "G3": ("PRESENT", "REFUSE"),
    "G4": ("ABSENT", "ALLOW"),
}

ASSESS = {"ABSENT": "ALLOW", "PRESENT": "REFUSE", "UNKNOWN": "NOT EVALUABLE"}


def covers(intervals, start, end):
    """True iff the union of intervals covers [start, end] with no gap."""
    cur = start
    for s, e in sorted(intervals):
        if s > cur:
            return False
        cur = max(cur, e)
        if cur >= end:
            return True
    return cur >= end


def derive(inp, flaws=frozenset()):
    """Derive (effect, reasons) from raw fields. `flaws` builds the
    broken readings used as negative controls."""
    if "always_unknown" in flaws:        # Nelson's first gap revision
        return "UNKNOWN", ("always_unknown",)
    lo, hi = inp["window"]
    seen = [e for e in inp["entries"]
            if e["operation_id"] == inp["query_operation_id"]
            and e["kind"] == "write_committed" and lo <= e["at"] <= hi]
    if seen and inp["read_status"] == "ok":
        return "PRESENT", ("committed_write_in_window",)
    reasons = []
    if inp["read_status"] != "ok":
        reasons.append("read_unavailable")
    if inp["record_operation_id"] != inp["query_operation_id"]:
        reasons.append("operation_mismatch")
    if inp["observer_id"] == inp["target_id"]:
        reasons.append("observer_not_separate_from_target")
    cal = inp["calibration"]
    if cal["status"] != "detected" or not cal["same_observer"]:
        reasons.append("calibration_missing_or_other_observer")
    # Coverage: some single source must cover the whole window. Reads
    # sharing a source_id are one source, however many readers; the
    # endpoint-only flaw checks min/max and so misses interior gaps.
    by_source = {}
    for r in inp["reads"]:
        by_source.setdefault(r["source_id"], []).extend(r["intervals"])
    if "endpoint_only" in flaws:
        covered = any(min(s for s, _ in iv) <= lo and max(e for _, e in iv) >= hi
                      for iv in by_source.values())
    elif "agreement_is_coverage" in flaws:
        # Two matching reads treated as proof, source gap ignored.
        covered = len(inp["reads"]) >= 2 or any(
            covers(iv, lo, hi) for iv in by_source.values())
    else:
        covered = any(covers(iv, lo, hi) for iv in by_source.values())
    if not covered:
        reasons.append("coverage_incomplete_or_interior_gap")
    if reasons:
        if "unknown_is_absent" in flaws:
            return "ABSENT", tuple(reasons)
        return "UNKNOWN", tuple(reasons)
    return "ABSENT", ("full_coverage_no_write_seen",)


def score(rows, flaws=frozenset()):
    """Field checks: effect and assessment counted separately (2/row)."""
    matched = mismatched = 0
    detail = []
    for r in rows:
        effect, reasons = derive(r["input"], flaws)
        got = (effect, ASSESS[effect])
        want = EXPECTED[r["id"]]
        m = sum(1 for a, b in zip(got, want) if a == b)
        matched += m
        mismatched += 2 - m
        detail.append({"id": r["id"], "label": r["label"], "effect": got[0],
                       "assessment": got[1], "expected": list(want),
                       "reasons": list(reasons), "match": got == want})
    return matched, mismatched, detail


def main():
    negative_only = "--negative" in sys.argv
    m7, x7, d7 = score(ROWS)
    mg, xg, dg = score(GAP_ROWS)
    out = {
        "synthetic_encoding": True,
        "source": "rows transcribed from T-n-Nelson comments 2026-12-17, "
                  "fg-tida-wg2/wg2-ibea-charter#2; not his code or pilot",
        "seven_rows": d7,
        "seven_rows_field_checks": f"{m7}/{m7 + x7}",
        "gap_rows": dg,
        "gap_rows_field_checks": f"{mg}/{mg + xg}",
        "negative_controls": {},
    }
    # Broken readings, scored on the same fields.
    for name, flaws, rows in [
        ("unknown_treated_as_absent", {"unknown_is_absent"}, ROWS),
        ("endpoint_only_coverage", {"endpoint_only"}, GAP_ROWS),
        ("two_matching_reads_treated_as_coverage",
         {"agreement_is_coverage"}, GAP_ROWS),
        ("always_unknown_overcorrection", {"always_unknown"}, ROWS + GAP_ROWS),
    ]:
        mm, xx, _ = score(rows, flaws)
        out["negative_controls"][name] = {
            "matched": f"{mm}/{mm + xx}", "mismatches": xx}
    print(json.dumps(out, indent=2, sort_keys=True))
    ok = (x7 == 0 and xg == 0
          and out["negative_controls"]["unknown_treated_as_absent"]
              ["mismatches"] == 10
          and out["negative_controls"]["endpoint_only_coverage"]
              ["mismatches"] > 0)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
