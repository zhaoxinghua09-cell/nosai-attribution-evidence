import json
# Field-derived receiver verdicts over SKIS intake fields (synthetic encoding of draft-martin-skis-00 §§4-6, not author's code)
def verdict(f):
    # REFUSE: positive evidence against
    if f.get("concealed_instructions") or f.get("undeclared_credential_access") or f.get("revoked") or f.get("digest_mismatch") or f.get("invalid_signature"):
        return "REFUSE"
    # NOT EVALUABLE: missing evidence
    if not f.get("source_verifiable") or not f.get("owner_named") or not f.get("inspectable") or not f.get("runtime_evidence") and f.get("level",0)>=2:
        return "NOT EVALUABLE"
    if f.get("approval_expired") or f.get("revocation_state_stale"):
        return "STALE"
    if f.get("conditions") and not f.get("conditions_met_receipt"):
        return "ALLOW_CONDITIONAL"
    if f.get("level")==3 and not f.get("independent_approver"):
        return "ESCALATE"
    return "ALLOW"
CASES=[
 ("clean L1",dict(source_verifiable=1,owner_named=1,inspectable=1,level=1),"ALLOW"),
 ("unknown source",dict(source_verifiable=0,owner_named=1,inspectable=1,level=1),"NOT EVALUABLE"),
 ("no owner",dict(source_verifiable=1,owner_named=0,inspectable=1,level=1),"NOT EVALUABLE"),
 ("uninspectable",dict(source_verifiable=1,owner_named=1,inspectable=0,level=2,runtime_evidence=1),"NOT EVALUABLE"),
 ("concealed",dict(source_verifiable=1,owner_named=1,inspectable=1,level=1,concealed_instructions=1),"REFUSE"),
 ("revoked",dict(source_verifiable=1,owner_named=1,inspectable=1,level=2,runtime_evidence=1,revoked=1),"REFUSE"),
 ("expired approval",dict(source_verifiable=1,owner_named=1,inspectable=1,level=2,runtime_evidence=1,approval_expired=1),"STALE"),
 ("stale revocation cache",dict(source_verifiable=1,owner_named=1,inspectable=1,level=2,runtime_evidence=1,revocation_state_stale=1),"STALE"),
 ("conditions unmet",dict(source_verifiable=1,owner_named=1,inspectable=1,level=2,runtime_evidence=1,conditions=["net-deny"],conditions_met_receipt=0),"ALLOW_CONDITIONAL"),
 ("conditions met",dict(source_verifiable=1,owner_named=1,inspectable=1,level=2,runtime_evidence=1,conditions=["net-deny"],conditions_met_receipt=1),"ALLOW"),
 ("L3 no indep approver",dict(source_verifiable=1,owner_named=1,inspectable=1,level=3,runtime_evidence=1,independent_approver=0),"ESCALATE"),
 ("L3 approver",dict(source_verifiable=1,owner_named=1,inspectable=1,level=3,runtime_evidence=1,independent_approver=1),"ALLOW"),
 ("digest mismatch",dict(source_verifiable=1,owner_named=1,inspectable=1,level=2,runtime_evidence=1,digest_mismatch=1),"REFUSE"),
 ("no runtime L2",dict(source_verifiable=1,owner_named=1,inspectable=1,level=2,runtime_evidence=0),"NOT EVALUABLE"),
]
def main():
    rows=[{"case":n,"got":verdict(f),"expected":e,"ok":verdict(f)==e} for n,f,e in CASES]
    always=sum(1 for _,_,e in CASES if e=="ALLOW")
    # SKIS Level0 conflation: cases 2,3,4,5 all Level0 in draft but split here
    print(json.dumps({"matched":f"{sum(r['ok'] for r in rows)}/{len(rows)}","always_allow_correct":f"{always}/{len(rows)}","level0_split":{"NOT EVALUABLE":3,"REFUSE":1},"rows":rows},indent=2,sort_keys=True))
if __name__=="__main__": main()
