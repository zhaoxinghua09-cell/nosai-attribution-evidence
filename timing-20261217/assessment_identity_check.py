#!/usr/bin/env python3
"""Evidence object vs assessment record identity; wrong-reference negative."""
import sys,hashlib,json
def h(x): return hashlib.sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()[:16]
ev1={"considered":100,"dispatch":100,"precision":"second"}
ev2={"considered":99.4,"dispatch":100.0,"precision":"subsecond"}
a1={"id":"A1","evidence":h(ev1),"precision":"second","conclusion":"timing_unresolved"}
def check(reass):
    return all([reass["references"]==a1["id"],reass["evidence"]==h(ev2),a1["conclusion"]=="timing_unresolved",ev1["precision"]=="second"])
good={"id":"A2","references":"A1","evidence":h(ev2),"conclusion":"before_dispatch"}
wrong={"id":"A2","references":"A9","evidence":h(ev2),"conclusion":"before_dispatch"}
rows=[check(good),not check(wrong),h(ev1)!=h(ev2)]
ok=sum(rows);print(f"assessment-identity: {ok}/3")
sys.exit(0 if ok==3 else 1)
