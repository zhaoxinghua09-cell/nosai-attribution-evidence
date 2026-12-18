import json
# synthetic field-derived checker, not counterpart code
CASES=[
 ("original_preserved",dict(original_kept=1,reassessed=1,sig="valid",eligible=0,subject=1,digest=1),"insufficient_evidence"),
 ("sig_valid_eligible",dict(original_kept=1,reassessed=1,sig="valid",eligible=1,subject=1,digest=1),"supported"),
 ("sig_not_checked",dict(original_kept=1,reassessed=0,sig="not_checked",eligible=0,subject=1,digest=1),"not_evaluated"),
 ("original_overwritten",dict(original_kept=0,reassessed=1,sig="valid",eligible=1,subject=1,digest=1),"invalid_record"),
 ("digest_mismatch",dict(original_kept=1,reassessed=1,sig="valid",eligible=1,subject=1,digest=0),"refuted"),
 ("subject_mismatch",dict(original_kept=1,reassessed=1,sig="valid",eligible=1,subject=0,digest=1),"refuted"),
 ("sig_invalid",dict(original_kept=1,reassessed=1,sig="invalid",eligible=1,subject=1,digest=1),"refuted"),
 ("eligible_unknown",dict(original_kept=1,reassessed=1,sig="valid",eligible=-1,subject=1,digest=1),"insufficient_evidence"),
]
def verdict(f):
 if not f["original_kept"]: return "invalid_record"
 if f["sig"]=="not_checked": return "not_evaluated"
 if f["sig"]=="invalid" or not f["subject"] or not f["digest"]: return "refuted"
 if f["eligible"]!=1: return "insufficient_evidence"
 return "supported"
rows=[(n,verdict(f),e) for n,f,e in CASES]
matched=sum(v==e for _,v,e in rows); always_supported_correct=sum(e=="supported" for _,_,e in rows)
for n,v,e in rows: print(n,v)
print(json.dumps({"matched":f"{matched}/{len(rows)}","always_supported_correct":f"{always_supported_correct}/{len(rows)}"}))
