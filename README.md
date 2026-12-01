# Coffee product formats and online consumer reviews — reproducibility repository

## Current manuscript cohort

Use `results_2026-11-28_title_audit/` for the manuscript. The earlier `results_2026-11-27/` is a historical pre-audit snapshot.

- Initial cohort (40-character threshold): 800,141 reviews; 16,898 products.
- Title audit: 183 flagged titles; 176 in the initial cohort; 7 outside it. Of the 176, 15 were retained as ready-to-drink, 19 reassigned to ground, 17 to instant, 116 excluded as outside scope and 9 provisionally excluded as ambiguous.
- Final cohort: 784,408 reviews; 16,773 products; 136,261 one- or two-star reviews.
- Final ready-to-drink group: 529 products; 13,944 reviews; review-weighted low ratings 25.13%, product-weighted 22.18%, difference −2.95 percentage points (2,000-product bootstrap 95% interval −5.70 to −0.04). The earlier +4.69 pp result must not be used for the revised manuscript.
- The screening was AI-assisted and title-only, not independent human adjudication. The 514 unflagged ready-to-drink products were not independently audited. Exact reconstruction requires the private per-product title-audit decision file; it is not publicly redistributed.
- Two independent human coders evaluated 400 reviews before the title audit; disagreements were not adjudicated. Screening metrics use 399 eligible reviews, separately against each coder. This enriched validation sample does not estimate population-wide screening accuracy. Lexical matches do not measure verified complaint prevalence.

## Repository contents

- `scripts/coffee_pipeline_v2.py`: source extraction, original title classification and regular expressions.
- `scripts/audit_title_candidates.py`: flag candidate titles for private review.
- `scripts/apply_private_title_audit.py`: apply the private 183-row decision mapping and check revised cohort totals.
- `scripts/extended_analysis.py`: review/product weighting, threshold analysis, 2,000 product bootstrap resamples and clustered logistic GLM.
- `scripts/reproduce_validation_400.py`, `scripts/reproduce_kappa_ci_2000.py`, `coding_derived/validation_400_packed.json`: anonymised aligned binary coding decisions, screening metrics and kappa uncertainty.
- `scripts/make_figures.py`: redraw five manuscript figures in English as SVG and PNG from final archived CSV results.
- `scripts/reproduce_supplementary_S2_S3.py`: independently recalculate S2 and S3 from the original pre-audit extractions.
- `results_2026-11-28_title_audit/`: final numeric outputs; S1 validation, S2 length sensitivity and S3 year counts. S2 and S3 refer to pre-audit cohorts (see folder note).
- `results_aggregated/`: pre-audit descriptive outputs and human validation results.
- `DATA_RIGHTS_NOTICE.md`, `source_provenance/source_checksums.json`, `requirements.txt`: rights, original source provenance and dependencies.

## Reproduce figures and validation without downloading Amazon data

Run from the repository root:

```bash
python -m pip install -r requirements.txt
python scripts/make_figures.py
python scripts/reproduce_validation_400.py
python scripts/reproduce_kappa_ci_2000.py
```

Figures use the final archived CSVs by default and are written to `figures_reproduced/`. The new figure script redraws the numeric results; it does not promise pixel-identical layout to the Word manuscript.

## Recalculate full-sample results locally

Original source: [Amazon Reviews'23 — McAuley Lab](https://amazon-reviews-2023.github.io/), category `Grocery_and_Gourmet_Food`. Obtain the official review and product metadata files directly from the source. Do not commit source text, product titles or review-level records.

```bash
python scripts/coffee_pipeline_v2.py extract --metadata meta_Grocery_and_Gourmet_Food.jsonl.gz --reviews Grocery_and_Gourmet_Food.jsonl.gz --out private_work/base40 --min-characters 40
python scripts/coffee_pipeline_v2.py extract --metadata meta_Grocery_and_Gourmet_Food.jsonl.gz --reviews Grocery_and_Gourmet_Food.jsonl.gz --out private_work/base0 --min-characters 0
python scripts/reproduce_supplementary_S2_S3.py --unfiltered private_work/base0/coffee_reviews_extracted.csv.gz --filtered private_work/base40/coffee_reviews_extracted.csv.gz --out private_work/supplementary
python scripts/audit_title_candidates.py --metadata-audit private_work/base40/metadata_classification_audit.csv --out private_work/private_title_candidates.csv
```

The candidate list is not the final decision mapping. For exact audited cohort reconstruction, place the original author-held 183-row mapping in `private_work/private_title_audit.csv` (columns `parent_asin` and `önerilen_kod`). Do not substitute new decisions or publish the mapping. Subject to data rights and availability, contact the authors for access arrangements.

```bash
python scripts/apply_private_title_audit.py --input private_work/base40/coffee_reviews_extracted.csv.gz --audit private_work/private_title_audit.csv --out private_work/corrected/coffee_reviews_extracted.csv.gz
python scripts/coffee_pipeline_v2.py analyse --out private_work/corrected
python scripts/extended_analysis.py --input private_work/corrected/coffee_reviews_extracted.csv.gz --out private_work/corrected/extended --bootstrap 2000 --seed 20261123
```

Compare regenerated outputs with the corresponding archived results, allowing for display rounding. The model is an observational binomial GLM with product-clustered robust standard errors. Bootstrap intervals do not measure classification uncertainty. The supplemental reconstruction code has not been independently rerun on the original full corpus for this repository update.

## Rights and citation

See `DATA_RIGHTS_NOTICE.md`. Public access does not establish a general reuse licence. No DOI has been assigned. Cite the original data source and identify the repository commit used. The public aggregates and code allow examination of the reported outputs; the exact audited cohort is conditional on access to the private decision mapping.
