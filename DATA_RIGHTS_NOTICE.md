# Data rights and verification limits

The original Amazon Reviews'23 review texts, translated reviews, product titles and reviewer identities are not redistributed. Obtain the source data from https://amazon-reviews-2023.github.io/ subject to its terms.

The 400-review validation data are shared as aligned bit-packed binary category decisions without original review text, source record IDs or product titles. Two independent coders evaluated the same 400 comments before the title audit. Disagreements were not adjudicated. Rule diagnostics exclude one out-of-scope comment (n=399). The enriched validation sample does not estimate population-wide screening accuracy.

The initial cohort contains 800,141 reviews and 16,898 products. The final title-audited cohort contains 784,408 reviews and 16,773 products. The title-only screening was AI-assisted; it was not independent human adjudication. The 514 unflagged ready-to-drink products were not independently reviewed. The author-held per-product decision mapping and original title records are not shared publicly.

The logistic regression is a binomial GLM with product-cluster robust standard errors, not a mixed-effects model. Product bootstrap intervals do not measure title-classification error or annotation uncertainty. S2 and S3 describe the initial pre-audit cohorts.

No general code or derived-data reuse licence has been granted by this repository. Public access is provided for verification of research results.
