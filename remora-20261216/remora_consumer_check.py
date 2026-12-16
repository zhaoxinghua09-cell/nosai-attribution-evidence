#!/usr/bin/env python3
"""Independent consumer check: REMORA inventory v1.1 -> XR-0001 -> v1.2 draft.
Reads only the two pinned inventory JSON files given as arguments.
Does not execute REMORA code. Mutations are in-memory negative controls.
"""
import copy, hashlib, json, re, sys, urllib.request
from collections import Counter

PINNED={
 'v11':'https://raw.githubusercontent.com/darklordVirtual/REMORA-research/6c9ec7266289988849aec109b87c7b520e7ee654/provenance/REMORA-ATTRIBUTION-INVENTORY-v1.json',
 'v12':'https://raw.githubusercontent.com/darklordVirtual/REMORA-research/c6c4d5bff802ff1537f6f200375cae300515c32c/provenance/REMORA-ATTRIBUTION-INVENTORY-v1.json'}
def load(p):
    raw=open(p,'rb').read() if p else None
    return json.loads(raw), hashlib.sha256(raw).hexdigest()
def load_url(u):
    raw=urllib.request.urlopen(u,timeout=60).read()
    return json.loads(raw), hashlib.sha256(raw).hexdigest()
def by_id(inv): return {r['id']:r for r in inv['records']}

def gaps(v11,v12,h11):
    g=[]; r11,r12=by_id(v11),by_id(v12)
    if v12.get('previous_inventory_sha256')!=h11: g.append('previous_hash_mismatch')
    if set(r11)!=set(r12): g.append('record_id_set_changed')
    if len(r12)!=len(v12['records']): g.append('duplicate_record_id')
    if len({r['claim_id'] for r in v12['records']})!=len(v12['records']): g.append('duplicate_claim_id')
    for r in v12['records']:
        if not r['claim_id'].endswith(':'+r['id']): g.append(f"claim_id_record_mismatch:{r['id']}")
    corr=[c for r in v12['records'] for c in r.get('corrections',[])]
    if v12.get('corrections_count')!=len(corr): g.append('corrections_count_mismatch')
    for r in v12['records']:
        old=r11.get(r['id'],{})
        # claim identity must bind claim text: a materially corrected claim
        # keeping the identical claim_id is flagged for a version/hash.
        if old.get('claim')!=r.get('claim') and old.get('claim_id')==r.get('claim_id'):
            g.append(f"claim_id_not_bound_to_claim_text:{r['id']}")
        for c in r.get('corrections',[]):
            if isinstance(old.get(c['field']),str) and c.get('from')!=old[c['field']]:
                g.append(f"correction_from_mismatch:{r['id']}:{c['field']}")
            if not c.get('basis') or not c.get('to'): g.append(f"correction_incomplete:{r['id']}")
        s=r.get('source',{}); rr=s.get('revision_resolution',{})
        if not s.get('revision') and not s.get('revision_status'): g.append(f"null_revision_without_status:{r['id']}")
        if isinstance(s.get('revision'),str) and re.fullmatch(r'[0-9a-f]{7,39}',s['revision']): g.append(f"short_revision:{r['id']}")
        if rr.get('bound') and rr.get('evidence_time')!='established_later': g.append(f"bound_presented_as_observed:{r['id']}")
        if rr.get('evidence_time')=='established_later' and not rr.get('established_on'): g.append(f"established_later_without_date:{r['id']}")
        if rr.get('evidence_time')=='recorded_by_remora' and rr.get('established_on'): g.append(f"later_lookup_presented_as_recorded:{r['id']}")
        a=r.get('assessment',{})
        # Actor separation: top-level assessment credited to a reviewer on an
        # older version must not carry reason codes absent from that review.
        for xr in r.get('external_reviews',[]):
            if a.get('assessed_by') and xr['reviewer'] in a['assessed_by']:
                extra=set(a.get('reason_codes',[]))-set(xr.get('reason_codes',[]))
                if extra: g.append(f"producer_reasons_under_reviewer_name:{r['id']}:{','.join(sorted(extra))}")
                if old.get('claim')!=r.get('claim') and not a.get('changed_since_review'):
                    g.append(f"stale_review_applied_to_changed_claim:{r['id']}")
        if a.get('claim_support')=='supported':
            if not a.get('supported_scope'): g.append(f"supported_without_scope:{r['id']}")
            if 'lineage' in (a.get('supported_scope') or '') and 'implementation lineage' in a.get('not_established',[]):
                g.append(f"supported_scope_widened:{r['id']}")
            if a.get('signature_validity')=='supported' and not a.get('signature_evidence'):
                g.append(f"signature_inferred:{r['id']}")
    pa=r12.get('PA-SRC-003',{}); ext=r12.get('EXT-APS-06',{})
    if pa.get('assessment',{}).get('claim_support')!='insufficient_evidence': g.append('pa_src_003_not_insufficient')
    if not pa.get('assessment',{}).get('reason_codes'): g.append('pa_src_003_reasons_dropped')
    if ext.get('assessment',{}).get('claim_support')!='supported': g.append('ext_aps_06_not_supported')
    if not v12.get('external_reviews'): g.append('external_review_ledger_missing')
    return sorted(set(g))

def main():
    v11,h11=load(sys.argv[1]) if len(sys.argv)>2 else load_url(PINNED['v11'])
    v12,h12=load(sys.argv[2]) if len(sys.argv)>2 else load_url(PINNED['v12'])
    r11,r12=by_id(v11),by_id(v12)
    print(f"v1.1 sha256 {h11} records {len(v11['records'])} null_revisions {sum(1 for r in v11['records'] if not r['source'].get('revision'))}")
    print(f"v1.2 sha256 {h12} records {len(v12['records'])} null_revisions {sum(1 for r in v12['records'] if not r['source'].get('revision'))}")
    print('revision_status',dict(sorted(Counter(r['source'].get('revision_status') for r in v12['records']).items())))
    print('evidence_time',dict(sorted(Counter((r['source'].get('revision_resolution') or {}).get('evidence_time') or 'no_revision' for r in v12['records']).items())))
    print('corrections',sum(len(r.get('corrections',[])) for r in v12['records']))
    base=gaps(v11,v12,h11); print('actual_gaps',len(base))
    for x in base: print(' GAP',x)
    def mut(name,fn):
        m=copy.deepcopy(v12); fn(by_id(m),m); gg=gaps(v11,m,h11)
        new=[x for x in gg if x not in base]
        print(f"negative {name}: {'detected' if new else 'MISSED'} {new}")
        return bool(new)
    results=[
      mut('claim_id_swap',lambda r,m:(r['PA-SRC-003'].update(claim_id=r['EXT-APS-06']['claim_id']),r['EXT-APS-06'].update(claim_id='remora-attribution-v1:PA-SRC-003'))),
      mut('bound_as_observed',lambda r,m:r['PA-SRC-003']['source']['revision_resolution'].update(evidence_time='recorded_by_remora')),
      mut('later_as_recorded',lambda r,m:next(x for x in m['records'] if (x['source'].get('revision_resolution') or {}).get('evidence_time')=='established_later' and not x['source']['revision_resolution'].get('bound'))['source']['revision_resolution'].update(evidence_time='recorded_by_remora')),
      mut('supported_scope_widened',lambda r,m:r['EXT-APS-06']['assessment'].update(supported_scope='implementation lineage established')),
      mut('signature_inferred',lambda r,m:r['EXT-APS-06']['assessment'].update(signature_validity='supported')),
      mut('correction_from_altered',lambda r,m:r['PA-SRC-003']['corrections'][0].update(**{'from':'altered'})),
      mut('xr_ledger_deleted',lambda r,m:m.update(external_reviews=[])),
      mut('stale_review_changed_claim',lambda r,m:r['PA-SRC-003']['assessment'].update(changed_since_review=False)),
      mut('producer_reason_under_reviewer',lambda r,m:r['EXT-APS-06']['assessment'].update(reason_codes=['producer_added'])),
      mut('null_revision_no_status',lambda r,m:next(x for x in m['records'] if not x['source'].get('revision'))['source'].update(revision_status=None)),
      mut('short_revision',lambda r,m:r['PA-SRC-003']['source'].update(revision='4d41d907')),
      mut('previous_hash_altered',lambda r,m:m.update(previous_inventory_sha256='0'*64)),
      mut('corrections_count_altered',lambda r,m:m.update(corrections_count=51)),
      mut('pa_reasons_dropped',lambda r,m:r['PA-SRC-003']['assessment'].update(reason_codes=[])),
    ]
    print(f"negative_controls_detected {sum(results)}/{len(results)}")
if __name__=='__main__': main()
