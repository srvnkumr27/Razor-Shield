# RazorShield Model Card

## Model

- Algorithm: LightGBM binary classifier
- Objective: transaction fraud-risk classification
- Random seed: 42
- Number of input features: 11
- Threshold: 0.07
- Threshold selection: validation set only

## Data split

IEEE-CIS Fraud Detection data is ordered by `TransactionDT` and split chronologically:

- Train: 413,378 rows (70%)
- Validation: 88,581 rows (15%)
- Held-out test: 88,581 rows (15%)

The held-out test set is used for final reporting and not threshold selection.

## Held-out test performance

- PR-AUC: 0.1271
- ROC-AUC: 0.7473
- Precision: 17.61%
- Recall: 41.49%
- F1: 24.72%
- False-positive rate: 7.00%
- TP: 1,279
- FP: 5,985
- TN: 79,513
- FN: 1,804

## Cost assumption

Threshold selection uses 10 cost units per false negative and 1 per false positive. This is an illustrative optimization objective, not a claim about actual rupee loss.

Held-out test error cost: `10 × 1,804 + 1 × 5,985 = 24,025` illustrative units.

## Intended use

- Merchant fraud-risk triage
- Hackathon demonstration
- Defensive transaction screening research
- Human-in-the-loop review prioritization

## Out of scope

- Offensive fraud activity
- Payment-system exploitation
- Bypassing fraud controls
- Unsupervised automatic customer denial in production
- Identity verification or credit underwriting

## Known limitations

The compact feature set excludes behavioral velocity, historical customer/device relationships, merchant-specific patterns and many transaction/network signals. The model may therefore have weaker precision than a production fraud stack and can generate substantial false positives.

The displayed billing/shipping mismatch is contextual and is not included in the trained score.

## Monitoring recommendations

A production system should monitor precision/recall by merchant and segment, alert volume, calibration, drift, false-positive customer friction, missed-fraud cost, reviewer workload and changes in the underlying fraud base rate.
