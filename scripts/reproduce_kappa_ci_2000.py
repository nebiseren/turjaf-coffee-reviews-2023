#!/usr/bin/env python3
"""Recompute 2,000 paired-review Cohen-kappa bootstrap intervals from text-free labels."""
from pathlib import Path
import json,base64,random,csv
root=Path(__file__).resolve().parent.parent
p=json.loads((root/'coding_derived/validation_400_packed.json').read_text())
raw=base64.b64decode(p['data_b64'])
rows=[]
for offset in range(0,len(raw),2):
    v=int.from_bytes(raw[offset:offset+2],'big')
    rows.append([(v>>(14-k))&1 for k in range(15)])
assert len(rows)==400
n=len(rows); rng=random.Random(20261123)
def kappa(a,b):
    observed=sum(x==y for x,y in zip(a,b))/n
    x=sum(a);y=sum(b);expected=(x*y+(n-x)*(n-y))/n**2
    return (observed-expected)/(1-expected) if expected<1 else None
out=[]
for idx,cat in enumerate(p['category_order']):
    a=[r[idx] for r in rows];b=[r[idx+5] for r in rows]
    draws=[]
    for _ in range(2000):
        indices=[rng.randrange(n) for __ in range(n)]
        value=kappa([a[i] for i in indices],[b[i] for i in indices])
        if value is not None:draws.append(value)
    draws.sort()
    lo=draws[int(.025*len(draws))]
    hi=draws[min(len(draws)-1,int(.975*len(draws)))]
    out.append(dict(code=cat,n=n,agreement=sum(x==y for x,y in zip(a,b))/n,
                    disagree=sum(x!=y for x,y in zip(a,b)),kappa=kappa(a,b),
                    CI_lo=lo,CI_hi=hi,reps=2000,seed=20261123))
w=csv.DictWriter(__import__('sys').stdout,fieldnames=list(out[0]))
w.writeheader();w.writerows(out)
