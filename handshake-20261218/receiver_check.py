import json
# Synthetic field encoding transcribed from draft-intra-handshake-fail-70 Tables 5/13 and Sec.14.
# Not the authors' ProVerif artifacts; no formal model was run.
def verdict(c):
    if c.get("authority")=="withdrawn" or c.get("binding_claim_exceeds_proven"): return "REFUSE"
    if c.get("evidence_age")=="expired" or c.get("revocation_cache")=="stale": return "STALE"
    if c.get("reference_values")=="missing" or c.get("authority")=="unknown" or c.get("verifier")=="unreachable": return "NOT EVALUABLE"
    if c.get("condition_receipt")=="missing": return "ALLOW_CONDITIONAL"
    if c.get("human_decision_required"): return "ESCALATE"
    if c.get("g3") and c.get("fresh") and c.get("authority")=="covers": return "ALLOW"
    if c.get("g2") and not c.get("g3"): return "ALLOW_CONDITIONAL"
    if c.get("g1") and not c.get("g2"): return "NOT EVALUABLE"
    return "REFUSE"
CASES=[
 ("mech1/2/4/6 level3 claim",dict(binding_claim_exceeds_proven=True),"REFUSE"),
 ("mech3/5/7 G1 only, level2 reliance",dict(g1=True),"NOT EVALUABLE"),
 ("proposed G1+G2, level2 with receipt pending",dict(g1=True,g2=True,condition_receipt="missing"),"ALLOW_CONDITIONAL"),
 ("proposed claimed as G3",dict(g1=True,g2=True,binding_claim_exceeds_proven=True),"REFUSE"),
 ("expat post-handshake G3 fresh authority covers",dict(g1=True,g2=True,g3=True,fresh=True,authority="covers"),"ALLOW"),
 ("valid evidence, authority withdrawn",dict(g3=True,fresh=True,authority="withdrawn"),"REFUSE"),
 ("valid evidence, authority unknown",dict(g3=True,fresh=True,authority="unknown"),"NOT EVALUABLE"),
 ("evidence expired",dict(g3=True,evidence_age="expired",authority="covers"),"STALE"),
 ("revocation cache stale",dict(g3=True,fresh=True,revocation_cache="stale",authority="covers"),"STALE"),
 ("reference values missing",dict(g3=True,fresh=True,reference_values="missing",authority="covers"),"NOT EVALUABLE"),
 ("verifier unreachable",dict(g3=True,fresh=True,verifier="unreachable",authority="covers"),"NOT EVALUABLE"),
 ("condition named, receipt missing",dict(g3=True,fresh=True,authority="covers",condition_receipt="missing"),"ALLOW_CONDITIONAL"),
 ("evidence complete, human must decide",dict(g3=True,fresh=True,authority="covers",human_decision_required=True),"ESCALATE"),
 ("relay: evidence from other machine, binding absent",dict(binding_claim_exceeds_proven=True),"REFUSE"),
]
rows=[{"case":n,"verdict":verdict(c),"expected":e,"match":verdict(c)==e} for n,c,e in CASES]
print(json.dumps({"matched":f"{sum(r['match'] for r in rows)}/{len(rows)}","always_allow_correct":f"{sum(e=='ALLOW' for _,_,e in CASES)}/{len(CASES)}","rows":rows},indent=2,sort_keys=True))
