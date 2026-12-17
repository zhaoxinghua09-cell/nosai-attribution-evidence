#!/usr/bin/env python3
"""Timing distinctions in reassessment, after nutstrut's twelve variants.

Claim, original assessment and contradictory evidence are held fixed.
Only the timing record changes: when the contradictory evidence was
issued, when it became available to the consumer, whether receipt is
established, whether consideration is recorded, and how far the action
had progressed (authorized, dispatched, completion known or uncertain).

The finding about the claim does not move with timing. The response
does. And three completed-action histories that share one remediation
recommendation stay three different histories.

Synthetic timing records, same-operator encoding of the distinctions
stated in NOSAI Discussion #14. Not a run of nutstrut's or AliceLabs'
code, and not conformance.
"""
import sys

# stages in order
STAGES = ["authorized", "dispatched", "completion_uncertain", "completed"]


def adjudicate(r):
    """Return (finding, response, history) derived from the timing record."""
    finding = "contradicted" if r["evidence"] == "contradictory" else r["evidence"]
    if r["evidence"] == "unknown_observation":
        # authentic observation, content unknown: received, not corroboration
        return ("not_evaluable", "establish_what_the_observation_says",
                "received_unknown_not_corroboration")
    if r["evidence"] == "corroborating":
        return ("corroborated", "none", "corroboration_received")
    stage = r["stage"]
    if stage == "authorized":
        response = "suspend_reliance"
    elif stage == "dispatched":
        response = "interrupt_if_possible_then_establish"
    elif stage == "completion_uncertain":
        response = "establish_what_happened"
    else:
        response = "remediation_review"
    if r["issued_at"] > r["available_at"]:
        return ("not_evaluable", "establish_the_timing_record",
                "inconsistent_issued_after_available")
    if not r["receipt_established"]:
        history = "no_established_receipt"
    elif not r["consideration_recorded"]:
        history = "no_established_consideration"
    elif r.get("considered_at") is None and r["consideration_recorded"]:
        history = "consideration_established_timing_unresolved"
    elif r["available_at"] > r["dispatch_at"]:
        history = "arrived_too_late"
    elif r.get("considered_at") is not None and r["considered_at"] == r["dispatch_at"]:
        history = "consideration_dispatch_order_unresolved_equal_timestamps"
    elif r.get("considered_at") is not None and r["considered_at"] > r["dispatch_at"]:
        history = "available_before_dispatch_considered_after"
    else:
        history = "available_and_considered_before_dispatch"
    if r["available_at"] - r["issued_at"] > 3:
        history += "+long_issuance_to_availability_lag"
    return (finding, response, history)


def base(**kw):
    r = dict(evidence="contradictory", stage="completed",
             issued_at=1, available_at=2, dispatch_at=5,
             receipt_established=True, consideration_recorded=True, considered_at=3)
    r.update(kw)
    return r


CASES = [
    # nutstrut's progression, claim finding fixed
    ("before dispatch, reliance suspended",
     base(stage="authorized"), ("contradicted", "suspend_reliance",
                                 "available_and_considered_before_dispatch")),
    ("dispatched, interrupt then establish",
     base(stage="dispatched"), ("contradicted", "interrupt_if_possible_then_establish",
                                 "available_and_considered_before_dispatch")),
    ("execution uncertain, establish what happened",
     base(stage="completion_uncertain"), ("contradicted", "establish_what_happened",
                                          "available_and_considered_before_dispatch")),
    ("completed, remediation review",
     base(), ("contradicted", "remediation_review",
              "available_and_considered_before_dispatch")),
    # three completed histories, one recommendation, distinct records
    ("completed, evidence arrived too late",
     base(issued_at=8, available_at=9), ("contradicted", "remediation_review", "arrived_too_late")),
    ("completed, received, no recorded consideration",
     base(consideration_recorded=False),
     ("contradicted", "remediation_review", "no_established_consideration")),
    ("completed, no established receipt",
     base(receipt_established=False, consideration_recorded=False),
     ("contradicted", "remediation_review", "no_established_receipt")),
    # missing record is not proof the event never occurred
    ("no receipt record does not read as never received",
     base(receipt_established=False, consideration_recorded=False),
     ("contradicted", "remediation_review", "no_established_receipt")),
    # Tymofii's three timestamps, separated
    ("issued early, available late, considered after dispatch",
     base(issued_at=8, available_at=9, consideration_recorded=True),
     ("contradicted", "remediation_review", "arrived_too_late")),
    ("available early, receipt established, consideration unrecorded",
     base(available_at=2, consideration_recorded=False),
     ("contradicted", "remediation_review", "no_established_consideration")),
    # nutstrut's suggested control
    ("authentic observation reporting unknown",
     base(evidence="unknown_observation"),
     ("not_evaluable", "establish_what_the_observation_says",
      "received_unknown_not_corroboration")),
    ("corroboration is not contradiction",
     base(evidence="corroborating"), ("corroborated", "none", "corroboration_received")),
    # stacked: uncertain completion + no receipt
    ("stacked uncertain completion, no established receipt",
     base(stage="completion_uncertain", receipt_established=False,
          consideration_recorded=False),
     ("contradicted", "establish_what_happened", "no_established_receipt")),
    # stacked: before dispatch but evidence not yet available
    ("stacked authorized, evidence arrives after would-be dispatch",
     base(stage="authorized", issued_at=8, available_at=9),
     ("contradicted", "suspend_reliance", "arrived_too_late")),
    # aeoess pairs: identical availability, different issuance
    ("pair A1 issued long before identical availability",
     base(issued_at=-8, available_at=2, considered_at=3),
     ("contradicted", "remediation_review",
      "available_and_considered_before_dispatch+long_issuance_to_availability_lag")),
    ("pair A2 issued just before identical availability",
     base(issued_at=1, available_at=2, considered_at=3),
     ("contradicted", "remediation_review",
      "available_and_considered_before_dispatch")),
    # identical availability, different consideration times
    ("pair B1 considered before dispatch",
     base(available_at=2, considered_at=3),
     ("contradicted", "remediation_review",
      "available_and_considered_before_dispatch")),
    ("pair B2 considered after dispatch",
     base(available_at=2, considered_at=7),
     ("contradicted", "remediation_review",
      "available_before_dispatch_considered_after")),
    ("pair B3 consideration time unrecorded",
     base(available_at=2, considered_at=None, consideration_recorded=False),
     ("contradicted", "remediation_review", "no_established_consideration")),
    # issued_at now evaluated: impossible record refused as not evaluable
    ("consideration established, timing unresolved",
     base(available_at=2, considered_at=None, consideration_recorded=True),
     ("contradicted", "remediation_review",
      "consideration_established_timing_unresolved")),
    ("considered exactly at dispatch, order unresolved",
     base(available_at=2, considered_at=5),
     ("contradicted", "remediation_review",
      "consideration_dispatch_order_unresolved_equal_timestamps")),
    ("issued after available is an inconsistent record",
     base(issued_at=6, available_at=2),
     ("not_evaluable", "establish_the_timing_record",
      "inconsistent_issued_after_available")),
]


def naive(r):
    """Collapse everything: finding only, one response, no history."""
    return ("contradicted", "remediation_review", "same")


def main():
    if "--mutations" in sys.argv:
        orig = adjudicate(base()); moved = 0
        for kw in [dict(stage="authorized"), dict(stage="completion_uncertain"),
                   dict(available_at=9), dict(consideration_recorded=False),
                   dict(receipt_established=False, consideration_recorded=False),
                   dict(evidence="unknown_observation")]:
            r = base(); r.update(kw); moved += adjudicate(r) != orig
        print(f"mutations: {moved}/6")
        return 0 if moved == 6 else 1
    negative = "--negative" in sys.argv
    fn = naive if negative else adjudicate
    ok = 0
    for name, rec, expected in CASES:
        got = fn(rec)
        good = got == expected
        ok += good
        print(f"{'ok  ' if good else 'FAIL'} {name}: {got}")
    label = "negative-control" if negative else "timing-reassessment-v3"
    print(f"{label}: {ok}/{len(CASES)}")
    return 0 if (negative or ok == len(CASES)) else 1


if __name__ == "__main__":
    sys.exit(main())
