import json
# synthetic field-derived checker, not counterpart code
CASES=[
 ("dispatch_only",dict(dispatched=1,arrived=0,evidence=1,independent=1,unknown_marked=1),"NOT EVALUABLE"),
 ("arrival_evidenced",dict(dispatched=1,arrived=1,evidence=1,independent=1,unknown_marked=1),"ALLOW"),
 ("no_evidence",dict(dispatched=1,arrived=1,evidence=0,independent=1,unknown_marked=1),"NOT EVALUABLE"),
 ("not_independent",dict(dispatched=1,arrived=1,evidence=1,independent=0,unknown_marked=1),"NOT EVALUABLE"),
 ("unknown_unmarked",dict(dispatched=1,arrived=0,evidence=0,independent=1,unknown_marked=0),"NOT EVALUABLE"),
 ("contradicted_arrival",dict(dispatched=1,arrived=-1,evidence=1,independent=1,unknown_marked=1),"REFUSE"),
]
def verdict(f):
 if f["arrived"]==-1: return "REFUSE"
 if not f["arrived"] or not f["evidence"] or not f["independent"]: return "NOT EVALUABLE"
 return "ALLOW"
rows=[(n,verdict(f),e) for n,f,e in CASES]
matched=sum(v==e for _,v,e in rows); always_allow_correct=sum(e=="ALLOW" for _,_,e in rows)
for n,v,e in rows: print(n,v)
print(json.dumps({"matched":f"{matched}/{len(rows)}","always_allow_correct":f"{always_allow_correct}/{len(rows)}"}))
