# Model comparison

## Metric and validation

All candidates used the same five stratified development folds (seed 42). For each subject, the project assigns sample weight 2 when the true pair is `ADHD_Outcome=1` and `Sex_F=1`, and weight 1 otherwise. It computes weighted binary F1 separately for each target and reports their arithmetic mean as the project score. The table reports fold mean and sample standard deviation. Accuracy is included for context.

All imputation, encoding, scaling, connectivity variance filtering, and supervised feature selection were fitted within each fold. The final tuned candidate was selected using development data only. The protected holdout was not used to choose features, candidates, or hyperparameters.

## Shared-fold results

| Model | ADHD weighted F1 | Sex weighted F1 | Project score | ADHD accuracy | Sex accuracy |
|---|---:|---:|---:|---:|---:|
| Dummy (most frequent) | 0.850 +/- 0.001 | 0.000 +/- 0.000 | 0.425 +/- 0.001 | 0.685 +/- 0.002 | 0.657 +/- 0.003 |
| Logistic Regression (metadata) | 0.827 +/- 0.038 | 0.534 +/- 0.058 | 0.681 +/- 0.029 | 0.767 +/- 0.031 | 0.588 +/- 0.033 |
| Logistic Regression (connectivity) | 0.701 +/- 0.022 | 0.572 +/- 0.026 | 0.637 +/- 0.016 | 0.575 +/- 0.036 | 0.647 +/- 0.042 |
| Logistic Regression (combined) | 0.804 +/- 0.017 | 0.584 +/- 0.041 | 0.694 +/- 0.017 | 0.713 +/- 0.023 | 0.669 +/- 0.039 |
| Linear SVM (metadata) | 0.822 +/- 0.039 | 0.520 +/- 0.030 | 0.671 +/- 0.010 | 0.760 +/- 0.035 | 0.576 +/- 0.030 |
| Linear SVM (connectivity) | 0.701 +/- 0.012 | 0.550 +/- 0.015 | 0.626 +/- 0.008 | 0.577 +/- 0.021 | 0.633 +/- 0.020 |
| Linear SVM (combined) | 0.797 +/- 0.016 | 0.586 +/- 0.067 | 0.691 +/- 0.033 | 0.694 +/- 0.017 | 0.655 +/- 0.052 |
| RBF SVM (combined) | 0.812 +/- 0.018 | 0.560 +/- 0.046 | 0.686 +/- 0.031 | 0.719 +/- 0.033 | 0.676 +/- 0.032 |
| KNN (metadata) | 0.855 +/- 0.016 | 0.233 +/- 0.025 | 0.544 +/- 0.009 | 0.749 +/- 0.023 | 0.631 +/- 0.019 |
| Soft probability average (combined) | 0.811 +/- 0.020 | 0.578 +/- 0.052 | 0.694 +/- 0.029 | 0.713 +/- 0.029 | 0.676 +/- 0.039 |
| Tuned Logistic Regression (combined) [FINAL] | 0.805 +/- 0.022 | 0.584 +/- 0.041 | 0.695 +/- 0.017 | 0.705 +/- 0.022 | 0.669 +/- 0.039 |

## Selection and interpretation

The tuned combined logistic model had the highest mean project score in the reported table (0.695). Its two target-specific regularization settings were C=1.0 for ADHD and C=0.1 for Sex_F; both classifiers used balanced class weights. The combined logistic and soft probability average rows are close, while the connectivity-only logistic score is lower. These results support the combined input choice within this random validation design. They do not establish that connectivity adds independent clinical signal: SDQ questionnaire features may be close proxies for diagnosis, and the data show site/year distribution shift.

The final model's C values were selected using the first three of the same five development folds used for its reported CV row. The holdout remained isolated, but this overlap makes the final CV mean selection-affected. A nested or separate selection/evaluation design would produce a less biased estimate; it was not run within the available compute time.
