#!/usr/bin/env python3
"""Reproduce unadjudicated coder kappa and regex accuracy without Amazon review text."""
import json, base64
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
P = json.loads((ROOT/'coding_derived/validation_400_packed.json').read_text(encoding='utf-8'))
CATEGORIES = P['category_order']
LABELS = P['label_order']
raw = base64.b64decode(P['data_b64'])
assert len(raw) == P['n_records']*2 == 800
records = []
for offset in range(0,len(raw),2):
    value = int.from_bytes(raw[offset:offset+2],'big')
    assert value < 2**15
    bits = [(value >> (14-j)) & 1 for j in range(15)]
    records.append({LABELS[k]:dict(zip(CATEGORIES,bits[k*5:(k+1)*5])) for k in range(3)})
excluded = set(P['out_of_scope_row_indices_zero_based'])
assert len(records) == 400 and len(excluded) == 1

def agreement(a,b):
    n=len(a)
    observed=sum(x==y for x,y in zip(a,b))/n
    pa=sum(a)/n; pb=sum(b)/n
    expected=pa*pb+(1-pa)*(1-pb)
    return dict(n=n,agreement=observed,kappa=(observed-expected)/(1-expected),disagreements=sum(x!=y for x,y in zip(a,b)))

def diagnostics(y,p):
    tp=sum(a==1 and b==1 for a,b in zip(y,p))
    fp=sum(a==0 and b==1 for a,b in zip(y,p))
    fn=sum(a==1 and b==0 for a,b in zip(y,p))
    tn=sum(a==0 and b==0 for a,b in zip(y,p))
    precision=tp/(tp+fp) if tp+fp else None
    recall=tp/(tp+fn) if tp+fn else None
    f1=2*precision*recall/(precision+recall) if precision is not None and recall is not None and precision+recall else None
    return dict(n=tp+fp+fn+tn,TP=tp,FP=fp,FN=fn,TN=tn,precision=precision,recall=recall,F1=f1)

out={'n_human_agreement':len(records),'n_regex_comparison':len(records)-len(excluded),'adjudication':False,'categories':{}}
for cat in CATEGORIES:
    a=[r['coder_M'][cat] for r in records]
    b=[r['coder_S'][cat] for r in records]
    p=[r['automatic_regex'][cat] for r in records]
    valid=[i for i in range(len(records)) if i not in excluded]
    out['categories'][cat]={
        'human_agreement': agreement(a,b),
        'regex_vs_M':diagnostics([a[i] for i in valid],[p[i] for i in valid]),
        'regex_vs_S':diagnostics([b[i] for i in valid],[p[i] for i in valid])}
print(json.dumps(out,ensure_ascii=False,indent=2))
