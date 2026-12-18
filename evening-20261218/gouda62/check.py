import json
# synthetic field-derived checker, not counterpart code
CASES=[
 ("valid_release",dict(owner=1,authority=1,scope=1,valid=1,revoked=0,evidence=1,late=0,condition=0,receipt=0),"ALLOW"),
 ("owner_not_authority",dict(owner=1,authority=0,scope=1,valid=1,revoked=0,evidence=1,late=0,condition=0,receipt=0),"NOT EVALUABLE"),
 ("authority_out_of_scope",dict(owner=1,authority=1,scope=0,valid=1,revoked=0,evidence=1,late=0,condition=0,receipt=0),"REFUSE"),
 ("authority_expired",dict(owner=1,authority=1,scope=1,valid=0,revoked=0,evidence=1,late=0,condition=0,receipt=0),"STALE"),
 ("delegation_revoked",dict(owner=1,authority=1,scope=1,valid=1,revoked=1,evidence=1,late=0,condition=0,receipt=0),"REFUSE"),
 ("evidence_missing",dict(owner=1,authority=1,scope=1,valid=1,revoked=0,evidence=0,late=0,condition=0,receipt=0),"NOT EVALUABLE"),
 ("late_evidence_no_reassess",dict(owner=1,authority=1,scope=1,valid=1,revoked=0,evidence=1,late=1,condition=0,receipt=0),"STALE"),
 ("conditional_with_receipt",dict(owner=1,authority=1,scope=1,valid=1,revoked=0,evidence=1,late=0,condition=1,receipt=1),"ALLOW_CONDITIONAL"),
 ("conditional_no_receipt",dict(owner=1,authority=1,scope=1,valid=1,revoked=0,evidence=1,late=0,condition=1,receipt=0),"NOT EVALUABLE"),
 ("no_owner",dict(owner=0,authority=1,scope=1,valid=1,revoked=0,evidence=1,late=0,condition=0,receipt=0),"NOT EVALUABLE"),
]
def verdict(f):
 if f["revoked"] or (f["authority"] and not f["scope"]): return "REFUSE"
 if not f["owner"] or not f["authority"] or not f["evidence"]: return "NOT EVALUABLE"
 if not f["valid"] or f["late"]: return "STALE"
 if f["condition"]: return "ALLOW_CONDITIONAL" if f["receipt"] else "NOT EVALUABLE"
 return "ALLOW"
rows=[(n,verdict(f),e) for n,f,e in CASES]
matched=sum(v==e for _,v,e in rows); always_allow_correct=sum(e=="ALLOW" for _,_,e in rows)
for n,v,e in rows: print(n,v)
print(json.dumps({"matched":f"{matched}/{len(rows)}","always_allow_correct":f"{always_allow_correct}/{len(rows)}"}))
