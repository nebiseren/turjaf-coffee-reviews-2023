#!/usr/bin/env python3
"""Apply a private title-audit action list to the extracted Amazon coffee cohort.

Audit CSV columns: parent_asin, önerilen_kod. Valid actions:
ready_drink (keep), ground, instant, exclude, exclude_pending_confirmation.

The audit mapping is an author-generated derivative of source metadata and is NOT
committed to the public repository. This script does not reproduce the exact
published sample without that mapping. Avoid committing resulting raw review rows.
"""
import argparse
import json
from pathlib import Path
import pandas as pd

VALID={"ready_drink","ground","instant","exclude","exclude_pending_confirmation"}
BASELINE_N=800141
BASELINE_PRODUCTS=16898

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--input",required=True,help="locally extracted coffee_reviews_extracted.csv.gz")
    p.add_argument("--audit",required=True,help="PRIVATE CSV with parent_asin and önerilen_kod")
    p.add_argument("--out",required=True,help="PRIVATE corrected .csv.gz; DO NOT commit")
    a=p.parse_args()
    d=pd.read_csv(a.input,dtype={"parent_asin":str},low_memory=False)
    audit=pd.read_csv(a.audit,dtype={"parent_asin":str},encoding="utf-8-sig")
    if len(d)!=BASELINE_N or d.parent_asin.nunique()!=BASELINE_PRODUCTS:
        raise ValueError("Base cohort mismatch; halt before reassignment")
    if len(audit)!=183 or audit.parent_asin.nunique()!=183:
        raise ValueError("Expected exactly 183 unique audit identifiers")
    if set(audit["önerilen_kod"])-VALID:
        raise ValueError("Unrecognised title-audit action")
    found=set(d.parent_asin)
    matched=audit.loc[audit.parent_asin.isin(found)]
    if len(matched)!=176:
        raise ValueError(f"Expected 176 matched title-audit records; found {len(matched)}")
    if set(d.loc[d.parent_asin.isin(matched.parent_asin),"coffee_form"])!={"ready_drink"}:
        raise ValueError("Audited products are not all initially ready_drink")
    actions=matched.set_index("parent_asin")["önerilen_kod"].to_dict()
    d["_action"]=d.parent_asin.map(actions)
    d=d.loc[~d["_action"].isin(["exclude","exclude_pending_confirmation"])].copy()
    for f in ("ground","instant"):
        d.loc[d["_action"].eq(f),"coffee_form"]=f
    d.drop(columns=["_action"],inplace=True)
    if len(d)!=784408 or d.parent_asin.nunique()!=16773:
        raise ValueError("Revised totals differ from archived cohort audit")
    target=Path(a.out)
    target.parent.mkdir(parents=True,exist_ok=True)
    d.to_csv(target,index=False,compression="gzip")
    print(json.dumps({"reviews":len(d),"products":d.parent_asin.nunique(),"output":str(target)}))

if __name__=="__main__":
    main()
