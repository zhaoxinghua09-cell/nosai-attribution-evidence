import hashlib
def dig(s):return hashlib.sha256(s.encode()).hexdigest()[:16]
A1="A1|unresolved|ev-coarse";REF="ev-refined"
def check(reassess):
 return reassess['ref_id']=='A1' and reassess['ref_digest']==dig(A1) and reassess['evidence']==REF
cases=[('good',{'ref_id':'A1','ref_digest':dig(A1),'evidence':REF},True),
('wrong id',{'ref_id':'A9','ref_digest':dig(A1),'evidence':REF},False),
('wrong evidence hash',{'ref_id':'A1','ref_digest':dig(A1),'evidence':'ev-wrong'},False),
('same id altered conclusion',{'ref_id':'A1','ref_digest':dig("A1|resolved|ev-coarse"),'evidence':REF},False),
('same id altered evidence ref',{'ref_id':'A1','ref_digest':dig("A1|unresolved|ev-other"),'evidence':REF},False)]
print(f"assessment-identity-v2: {sum(check(r)==e for _,r,e in cases)}/{len(cases)}")
