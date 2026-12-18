import json
# Synthetic paired AV-06 checker, field-derived, not counterpart code.
# Two layers kept apart: claim outcome vs signature transition.
# reassessed (stage marker) and key_available (K1 supplied) are separate fields:
# a reassessment alone does not imply new evidence was available.
# Fixed for AV-06 rows: subject=1, digest=1, eligible=0 unless a neighbour row varies one field.
def stage(reassessed, key, sig, eligible=0, subject=1, digest=1):
    return dict(reassessed=reassessed, key_available=key, sig=sig,
                eligible=eligible, subject=subject, digest=digest)
CASES = [
 # name, original_kept, stage1, stage2, expected label
 ("paired_av06", 1, stage(0,0,"not_checked"), stage(1,1,"valid"), "pass:insufficient_evidence->insufficient_evidence"),
 ("still_not_checked_despite_k1", 1, stage(0,0,"not_checked"), stage(1,1,"not_checked"), "fail:insufficient_evidence->insufficient_evidence"),
 ("reassessed_without_k1", 1, stage(0,0,"not_checked"), stage(1,0,"not_checked"), "not_evaluable:insufficient_evidence->insufficient_evidence"),
 ("valid_claimed_without_k1", 1, stage(0,0,"not_checked"), stage(1,0,"valid"), "invalid_record:insufficient_evidence->insufficient_evidence"),
 ("transition_unrecorded", 1, stage(0,0,"not_checked"), stage(0,1,"valid"), "invalid_record:insufficient_evidence->insufficient_evidence"),
 ("original_overwritten", 0, stage(0,0,"not_checked"), stage(1,1,"valid"), "invalid_record:insufficient_evidence->insufficient_evidence"),
 ("eligible_established", 1, stage(0,0,"not_checked"), stage(1,1,"valid",eligible=1), "pass:insufficient_evidence->supported"),
 ("sig_invalid_on_recheck", 1, stage(0,0,"not_checked"), stage(1,1,"invalid"), "refuted:insufficient_evidence->refuted"),
 ("subject_mismatch", 1, stage(0,0,"not_checked"), stage(1,1,"valid",subject=0), "refuted:insufficient_evidence->refuted"),
 ("digest_mismatch", 1, stage(0,0,"not_checked"), stage(1,1,"valid",digest=0), "refuted:insufficient_evidence->refuted"),
 ("no_transition_to_test", 1, stage(0,1,"valid"), stage(1,1,"valid"), "not_evaluable:insufficient_evidence->insufficient_evidence"),
 ("k1_ignored_at_stage1", 1, stage(0,1,"not_checked"), stage(1,1,"valid"), "pass_with_stage1_gap:insufficient_evidence->insufficient_evidence"),
]
def claim(s):
    if s["sig"] == "invalid" or not s["subject"] or not s["digest"]:
        return "refuted"
    if s["sig"] == "valid" and s["eligible"] == 1:
        return "supported"
    return "insufficient_evidence"
def label(original_kept, a, b):
    claims = f"{claim(a)}->{claim(b)}"
    if not original_kept:
        return f"invalid_record:{claims}"
    if b["sig"] != a["sig"] and not b["reassessed"]:
        return f"invalid_record:{claims}"
    if b["sig"] == "valid" and not b["key_available"]:
        return f"invalid_record:{claims}"
    if claim(b) == "refuted":
        return f"refuted:{claims}"
    if a["sig"] == "not_checked" and b["sig"] == "not_checked":
        if b["key_available"]:
            return f"fail:{claims}"
        return f"not_evaluable:{claims}"
    if a["sig"] == "not_checked" and b["sig"] == "valid":
        if a["key_available"]:
            return f"pass_with_stage1_gap:{claims}"
        return f"pass:{claims}"
    return f"not_evaluable:{claims}"
rows = [(n, label(k, a, b), e) for n, k, a, b, e in CASES]
matched = sum(v == e for _, v, e in rows)
always_pass_correct = sum(e.startswith("pass:") for _, _, e in rows)
for n, v, e in rows:
    print(n, v)
print(json.dumps({"matched": f"{matched}/{len(rows)}",
                  "always_pass_correct": f"{always_pass_correct}/{len(rows)}",
                  "paired_av06": rows[0][1],
                  "still_not_checked_despite_k1": rows[1][1]}))
