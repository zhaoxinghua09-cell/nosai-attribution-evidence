import json
def strict(s):
    def hook(pairs):
        keys=[k for k,_ in pairs]
        if len(keys)!=len(set(keys)): raise ValueError('duplicate')
        return dict(pairs)
    return json.loads(s, object_pairs_hook=hook)
rows=[]
for c in ['{"a":1,"a":2}','{"a":1,"\\u0061":2}']:
    try: strict(c); rows.append(False)
    except ValueError: rows.append(True)
print(f"anton-dupkey: {sum(rows)}/{len(rows)} REFUSE")
