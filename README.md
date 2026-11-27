# Coffee product formats and online reviews — reproducibility files

**Research version:** 27 November 2026. **Data source:** [Amazon Reviews’23 / McAuley Lab](https://amazon-reviews-2023.github.io/), `Grocery_and_Gourmet_Food`.

## Scope

The source analysis includes **800,141 eligible reviews** linked to **16,898 products** across five coffee formats. The sample size and each format’s review/product counts were independently checked against the earlier analysis (`results_2026-11-27/run_report.json`). The files contain observational results and lexical-expression matches. Lexical matching is **not** equivalent to measuring actual complaint prevalence.

Two independent human coders (M and S) each coded the same 400 items, with 80 per format. The verification sample deliberately contained 50 rule-matching and 30 nonmatching reviews per format; the results are therefore not population-representative performance estimates. There was **no adjudication** of coder disagreements. One potentially out-of-scope coffee-machine item, flagged by both coders, is excluded only from automatic-screening diagnostics (n=399), **not** from the 400-item agreement summary.

## Structure

- The complete source code and text-free derived results are in `research_files_2026-11-27.tar.xz` (extract it to obtain the directory structure below).
- `scripts/coffee_pipeline_v2.py`: source extraction, five-format title classification, deduplication, and the original regular-expression dictionaries.
- `run_analysis.py`, `scripts/extended_analysis.py`, `scripts/make_figures.py`, `Colab_Analiz_Tamamla.ipynb`: regenerate advanced analyses using local official-source copies.
- `coding_derived/coder_A_labels.csv` and `coder_B_labels.csv`: human-coded 0/1 category labels, pseudonymous IDs, and no original review text. A corresponds to M and B to S in the manuscript.
- `coding_derived/automatic_screening_400.csv`: **original, unchanged rule-based predictions for those same 400 pseudonymous IDs**, computed from original text before publication; no review text is included.
- `scripts/reproduce_400_without_review_text.py`: regenerate coder agreement and 399-item diagnostics without downloading raw Amazon reviews.
- `results_aggregated/`: original descriptive tables and the validation results.
- `results_2026-11-27/`: advanced outputs from the real-data Colab run: minimum-review thresholds, product-cluster percentile bootstrap intervals (2,000 draws), year/verified purchase/text-length adjusted logistic model with product-cluster robust standard errors, figures, and the run audit.
- `source_checksums.json` and `source_provenance/`: source lineage/checksums, not raw data.

## Download and extract the reproducibility package

Download `research_files_2026-11-27.tar.xz` from this repository and extract it (`tar -xJf research_files_2026-11-27.tar.xz`). The archive contains the script files, pseudonymous category decisions, 27 November 2026 numeric outputs, checksums and supplementary tables. The figures can be regenerated from the data and scripts. The original Amazon comments and personally identifying reviewer information are not redistributed.

## Check human validation (works without raw data)

```bash
python scripts/reproduce_400_without_review_text.py
```

The generated file `validation_400_reproduced.json` contains each coder’s Cohen’s kappa and, for the n=399 sample, all five rule-based 2×2 confusion matrices. The script checks the 400-item alignment and flagged-ID exclusion. Note that the coded labels are assessments by different people; they are **not** ground truth adjudicated by a third reviewer.

## Re-run full Amazon analysis

Download both official `Grocery_and_Gourmet_Food.jsonl[.gz]` and `meta_Grocery_and_Gourmet_Food.jsonl[.gz]` from the McAuley Lab repository; retain those files locally. The `run_analysis.py` script may take substantial storage and computation time. Its scripts output the 1/5/10-review threshold analyses, 2,000-product-bootstrap outputs, and product-cluster robust logistic results. Check the cohort audit for 800,141 reviews and 16,898 products, including by-format values, before relying on outputs.

```bash
python -m pip install -r requirements.txt
python run_analysis.py --data-dir /path/to/source/files --no-dialog
```

The extraction source script contains no adjudicated-validation step. Coders’ differences were not adjudicated. Use `scripts/reproduce_400_without_review_text.py` for the reported results.

## Rights, privacy and interpretation

The original Amazon reviews, review text, translated text, reviewer information, and product titles are **not redistributed here**. Derived labels are shared as research verification materials without original review texts. No open-source licence has yet been assigned to the code; see `DATA_RIGHTS_NOTICE.md` within the archive. Pseudonymous hashes may still be linkable to the source corpus; they must not be described as irreversibly anonymous. Source ownership and licensing are controlled by the dataset publisher. The ready-to-drink coffee category has not undergone complete independent product-title adjudication (183 candidates were previously flagged for review), so subgroup conclusions remain conditional on the original title rules. Bootstrap uncertainty covers variation among sampled products, not title misclassification or annotation uncertainty.

The logistic model is a GLM with **cluster-robust standard errors**; it is not a mixed-effects model and is not evidence of causality.

## Reference

Amazon Reviews’23 dataset: https://amazon-reviews-2023.github.io/