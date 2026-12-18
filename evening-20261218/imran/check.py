import json
# synthetic field-derived checker, not counterpart code
CASES=[
 ("nonce_match_fresh",dict(nonce=1,match=1,fresh=1,revocation="checked_clear"),"ALLOW"),
 ("nonce_mismatch",dict(nonce=1,match=0,fresh=1,revocation="checked_clear"),"REFUSE"),
 ("no_nonce_fresh_no_revocation",dict(nonce=0,match=0,fresh=1,revocation="no_check_performed"),"NOT EVALUABLE"),
 ("no_nonce_stale",dict(nonce=0,match=0,fresh=0,revocation="checked_clear"),"STALE"),
 ("revoked",dict(nonce=1,match=1,fresh=1,revocation="revoked"),"REFUSE"),
 ("revocation_unknown",dict(nonce=1,match=1,fresh=1,revocation="unknown"),"NOT EVALUABLE"),
 ("nonce_match_revocation_clear_stale",dict(nonce=1,match=1,fresh=0,revocation="checked_clear"),"STALE"),
 ("no_nonce_fresh_revocation_clear",dict(nonce=0,match=0,fresh=1,revocation="checked_clear"),"ALLOW_CONDITIONAL"),
]
def verdict(f):
 if f["revocation"]=="revoked" or (f["nonce"] and not f["match"]): return "REFUSE"
 if f["revocation"] in ("no_check_performed","unknown"): return "NOT EVALUABLE"
 if not f["fresh"]: return "STALE"
 if not f["nonce"]: return "ALLOW_CONDITIONAL"
 return "ALLOW"
rows=[(n,verdict(f),e) for n,f,e in CASES]
matched=sum(v==e for _,v,e in rows); always_allow_correct=sum(e=="ALLOW" for _,_,e in rows)
for n,v,e in rows: print(n,v)
print(json.dumps({"matched":f"{matched}/{len(rows)}","always_allow_correct":f"{always_allow_correct}/{len(rows)}"}))
