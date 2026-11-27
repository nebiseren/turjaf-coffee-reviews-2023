# Coffee product formats and online consumer reviews — reproducibility repository

**Research snapshot:** 27 November 2026  
**Original dataset:** [Amazon Reviews'23 — McAuley Lab](https://amazon-reviews-2023.github.io/), category `Grocery_and_Gourmet_Food`.

## Study cohort and interpretive limits

The original data analysis includes **800,141 eligible review records** from **16,898 products** classified by title into whole bean, ground, instant, capsules/pods and ready-to-drink coffee. Five format-specific record counts were checked against the previously analysed cohort; see `results_2026-11-27/run_report.json`. The low-rating indicator means 1–2 stars. Lexical matches are occurrences of prespecified regular-expression patterns; they are **not** independently verified complaint prevalence.

Two independent human coders assessed 400 comments (80 per format). The validation sample was enriched with 50 regex-matching and 30 nonmatching comments per format. The two coders' disagreements were **not adjudicated**. Their agreement uses 400 shared comments; comparisons with regex screening use 399 after removal of one out-of-scope item. The validation metrics therefore do **not** represent population-wide screening accuracy.

## Files available in this repository

- `scripts/coffee_pipeline_v2.py`: original Amazon-source streaming extraction and product-title classification, lexical regex rules and descriptive analyses.
- `scripts/reproduce_kappa_ci_2000.py`: paired 2,000-draw bootstrap for the five independent-coder kappa confidence intervals.
- `scripts/make_figures.py`: redraws the threshold, product-bootstrap difference and adjusted logistic-model figures from the CSV outputs.
- `scripts/audit_title_candidates.py`: locally flags ambiguous product titles for independent manual review; the generated title/ASIN file must remain private and the flag is not an exclusion decision.
- `scripts/extended_analysis.py`: thresholds of at least 1, 5 and 10 reviews per product, **2,000** product-bootstrap resamples, product-level review distribution and logistic GLM adjusted for year, verified purchase status and review length, with product-cluster robust standard errors.
- `coding_derived/validation_400_packed.json` plus `scripts/reproduce_validation_400.py`: complete aligned 0/1 decisions by two human coders and the rule-based predictions, stored as a compact 15-bit-per-comment matrix. No original review texts, public record IDs or titles are included.
- `results_aggregated/`: descriptive coffee-format tables, coder agreement, screening accuracy and uncertainty measures.
- `results_2026-11-27/`: full-data threshold, bootstrap and regression output tables, along with run and model audit JSON files.
- `DATA_RIGHTS_NOTICE.md`: rights and limitations of the shared research materials.

The charts in the manuscript can be redrawn from the numeric result tables. The original source files, their translations and reviewer-level text are not uploaded.

## Reproduce the 400-item validation without downloading Amazon data

Requires only Python's standard library.

```bash
python scripts/reproduce_validation_400.py
```

The output contains the five Cohen's kappa values (on 400 comments), each coder's regex screening precision/recall/F1 and the underlying 2×2 counts (on 399 comments). The 400 comment positions are an artificial ordering and do not expose source identifiers.

For the paired-review kappa uncertainty intervals, run `python scripts/reproduce_kappa_ci_2000.py`. This uses the same 400 ordered items and seed as the reported bootstrap.

## Reproduce the full-sample analysis

Download the official `Grocery_and_Gourmet_Food.jsonl[.gz]` and `meta_Grocery_and_Gourmet_Food.jsonl[.gz]` datasets from McAuley Lab. Place them locally (do not commit them to GitHub).

```bash
python -m pip install -r requirements.txt
python scripts/coffee_pipeline_v2.py extract --metadata meta_Grocery_and_Gourmet_Food.jsonl.gz --reviews Grocery_and_Gourmet_Food.jsonl.gz --out results
python scripts/coffee_pipeline_v2.py analyse --out results
python scripts/extended_analysis.py --input results/coffee_reviews_extracted.csv.gz --out results/extended --bootstrap 2000 --seed 20261123
```

To render the three supplemental result charts from the published CSVs, run `python scripts/make_figures.py --input results_2026-11-27`.

Before comparing statistical outputs, check the extracted cohort size, product counts and coffee-format distribution against `results_2026-11-27/run_report.json`. Source dataset revisions or different pre-processing can change results. The advanced GLM is an **observational association model**, not a causal effect estimate and not a mixed/random-effects model.

## Remaining limitation

For an independent scope check, run `python scripts/audit_title_candidates.py --metadata-audit results/metadata_classification_audit.csv --out private_title_review.csv` and keep the generated product-title file outside the public repository. The ready-to-drink subgroup was defined by a title classifier. A separate list of 183 potentially ambiguous product titles was flagged for manual review, and complete adjudication of that list has **not** been reported. Bootstrap intervals do not measure title-classification uncertainty. This limitation is preserved in the manuscript.

## Rights and citation

See `DATA_RIGHTS_NOTICE.md`. Public access does not imply a general reuse licence for source data or code. A DOI has not been assigned to this GitHub repository. For verification, reference the repository URL together with the specific commit or release used, and cite McAuley Lab's original Amazon Reviews'23 source separately.
