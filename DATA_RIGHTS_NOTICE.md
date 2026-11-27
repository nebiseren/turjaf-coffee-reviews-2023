# Data rights and verification limits

The original Amazon Reviews'23 review texts, translated reviews, product titles, and reviewer identities are not redistributed. Download the original data from https://amazon-reviews-2023.github.io/ subject to its terms.

The 400-review coded validation data are published as a compact bit-packed set of category labels with row-order alignment only, without review text, public review IDs, or product titles. Two independent coders evaluated the same 400 comments. Their disagreements were not adjudicated. The rule diagnostics exclude one out-of-scope comment (n=399). The validation sample was deliberately enriched with rule matches and cannot represent all 800,141 reviews.

The full-sample analysis covers 800,141 comments and 16,898 products. The logistic regression is a binomial GLM with product-cluster robust standard errors; it is not a mixed-effects model. The 2,000-replicate product bootstrap does not measure category-classification error or annotation uncertainty.

The 183 flagged ready-to-drink product titles have not been completely manually adjudicated. Findings for that subgroup must be interpreted as conditional on title-based classification.

No general code or derived-data reuse licence has been granted by this repository. Public access is provided for verification of the research results.
