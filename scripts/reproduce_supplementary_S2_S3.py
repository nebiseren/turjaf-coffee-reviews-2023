#!/usr/bin/env python3
"""Recalculate supplementary S2 and S3 on the PRE-title-audit cohorts."""
import argparse
from pathlib import Path
import pandas as pd

FORMS = ["whole_bean", "ground", "instant", "capsules_pods", "ready_drink"]
EXPECTED_0 = [192192,195175,56295,614328,36439]
EXPECTED_40 = [150993,140901,42821,434581,30845]

def load(path, expected):
    d = pd.read_csv(path, usecols=["coffee_form","rating","year","review_length"])
    counts = d.coffee_form.value_counts().reindex(FORMS, fill_value=0)
    if counts.tolist() != expected or len(d) != sum(expected):
        raise ValueError("Input does not match the archived pre-audit cohort: " + str(path))
    if not d.rating.isin([1,2,3,4,5]).all():
        raise ValueError("Invalid rating")
    d["low"] = d.rating.le(2)
    return d

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--unfiltered", type=Path, required=True, help="Extraction with --min-characters 0")
    p.add_argument("--filtered", type=Path, required=True, help="Extraction with --min-characters 40")
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    before = load(a.unfiltered, EXPECTED_0)
    after = load(a.filtered, EXPECTED_40)
    if not after.review_length.ge(40).all():
        raise ValueError("Filtered input contains short reviews")
    s2 = pd.DataFrame(index=FORMS)
    for suffix, d in [("before", before), ("after", after)]:
        g = d.groupby("coffee_form").low.agg(["size","mean"]).reindex(FORMS)
        s2["n_"+suffix] = g["size"]
        s2["low_"+suffix+"_pct"] = 100*g["mean"]
    s2["difference_pp"] = s2.low_after_pct-s2.low_before_pct
    s2.index.name = "coffee_form"
    s2.to_csv(a.out/"supplementary_S2_length_filter.csv", float_format="%.2f")
    if after.year.isna().any() or not after.year.isin(range(2003,2024)).all():
        raise ValueError("Unexpected year values in the archived filtered cohort")
    s3 = pd.crosstab(after.year.astype(int), after.coffee_form).reindex(index=range(2003,2024),columns=FORMS,fill_value=0)
    s3["total"] = s3.sum(axis=1)
    s3.index.name = "year"
    s3.to_csv(a.out/"supplementary_S3_year_distribution.csv")

if __name__ == "__main__":
    main()
