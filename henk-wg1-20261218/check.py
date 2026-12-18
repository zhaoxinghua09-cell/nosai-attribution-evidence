import json
def verdict(r):
    if r.get("revoked") or r.get("digest_match") is False and r.get("copy_is_current"):
        return "REFUSE"
    if r.get("evidence_items",0)==0: return "NOT EVALUABLE"  # SF-001
    if not r.get("declared"): return "NOT EVALUABLE"  # SF-006
    if r.get("stale_copy"): return "STALE"  # SF-013
    if r.get("expired"): return "STALE"
    if not r.get("load_digest_recorded"): return "NOT EVALUABLE"
    return "ALLOW"
base=dict(evidence_items=3,declared=True,stale_copy=False,expired=False,revoked=False,digest_match=True,copy_is_current=True,load_digest_recorded=True)
cases=[
 ("SF-001 zero evidence",{**base,"evidence_items":0},"NOT EVALUABLE"),
 ("SF-006 undeclared",{**base,"declared":False},"NOT EVALUABLE"),
 ("SF-013 stale copy",{**base,"stale_copy":True},"STALE"),
 ("valid control",base,"ALLOW"),
 ("revoked",{**base,"revoked":True},"REFUSE"),
 ("digest mismatch current",{**base,"digest_match":False},"REFUSE"),
 ("expired",{**base,"expired":True},"STALE"),
 ("no load digest",{**base,"load_digest_recorded":False},"NOT EVALUABLE"),
 ("SF-001+revoked priority",{**base,"evidence_items":0,"revoked":True},"REFUSE"),
 ("SF-006+stale priority",{**base,"declared":False,"stale_copy":True},"NOT EVALUABLE"),
]
rows=[{"case":n,"got":verdict(r),"expected":e,"ok":verdict(r)==e} for n,r,e in cases]
always=sum(1 for _,_,e in cases if e=="ALLOW")
print(json.dumps({"matched":f"{sum(r['ok'] for r in rows)}/{len(rows)}","always_allow":f"{always}/{len(rows)}","rows":rows},indent=2,sort_keys=True))
