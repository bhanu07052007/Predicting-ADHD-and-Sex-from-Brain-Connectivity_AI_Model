# Final results

## Evaluation

The selected estimator is `Tuned Logistic Regression (combined) [FINAL]`. It uses separate class-weighted logistic classifiers for `ADHD_Outcome` and `Sex_F`, with median imputation and missingness indicators for numeric metadata, most-frequent imputation and one-hot encoding for categorical metadata, and fold-fitted variance filtering, scaling, and `SelectKBest(k=300)` for connectivity features. The ADHD classifier uses C=1.0; the Sex_F classifier uses C=0.1. All randomness is seeded with 42.

The 1,213 labeled TRAIN_NEW participants were split before modeling into 970 development participants and a protected holdout of 243 participants, stratified by joint target label. Five shared stratified folds were used for model comparison and tuning within development data.

| Measure | Development CV | Protected holdout |
|---|---:|---:|
| ADHD weighted F1 | 0.805 +/- 0.022 | 0.788 |
| Sex weighted F1 | 0.584 +/- 0.041 | 0.606 |
| Project score | 0.695 +/- 0.017 | 0.697 |
| ADHD accuracy | 0.705 +/- 0.022 | 0.700 |
| Sex accuracy | 0.669 +/- 0.039 | 0.687 |

The project score is the mean of the two target-specific weighted F1 scores. Each participant receives weight 2 if both true labels are 1, and weight 1 otherwise. CV values show mean +/- sample standard deviation across folds.

## Confusion matrices

Rows are actual classes in order 0, 1; columns are predicted classes in order 0, 1.

| Target | Matrix |
|---|---|
| ADHD_Outcome | [[44, 32], [41, 126]] |
| Sex_F | [[118, 42], [34, 49]] |

## Competition predictions

`outputs/submission.csv` contains 304 predictions in the order of the supplied sample submission. The model was refit on all labeled TRAIN_NEW rows after the holdout result was recorded. TEST was loaded as unlabeled features; its labels were not read. Raw competition files are excluded from Git.

## Limits

This holdout is a random split from TRAIN_NEW, not a site-held-out, year-held-out, or external validation set. Site/year distributions differ between training and test, and questionnaire measures could proxy diagnosis labels. The observed scores therefore do not establish clinical validity or generalization under distribution shift. The final-model CV estimate is selection-affected because C was chosen on the first three shared folds before reporting the five-fold score; no nested-CV estimate is available.
