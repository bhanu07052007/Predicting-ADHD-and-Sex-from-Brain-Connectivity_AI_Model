# Phase 2: Data preprocessing and exploratory analysis

## Scope and safeguards

The full five-page Final_Project_Brief.pdf and Phase 1 dataset inspection report were reviewed before this work. The brief requires traditional machine learning, a fixed-seed 20% stratified holdout from the labeled training subjects, shared validation folds on the remaining development data, and fold-fitted preprocessing. Neural networks, external labeled data, and competition test labels are prohibited.

This phase used TRAIN_NEW only. TRAIN_OLD and TEST were not read by the Phase 2 analysis script. No classification model was trained, no global imputation or scaling was performed, and raw data files were not changed. The split was generated from the TRAIN_NEW target IDs and labels before the feature workbooks/CSV were loaded. After splitting, the feature merge and all EDA summaries and plots were restricted to development IDs. Holdout target combinations are reported solely to verify the requested joint stratification; the held-out subjects remain reserved for the final evaluation.

## Holdout and development split

- Fixed seed: **42**
- Stratification: joint target code formed from ADHD_Outcome and Sex_F, producing the four observed classes.
- Full TRAIN_NEW: **1,213 subjects**.
- Holdout: **243 subjects** (20.03%, due to rounding to a whole person).
- Development: **970 subjects**.

All four joint target groups have ample support for a stratified split. The holdout group counts are:

| ADHD_Outcome | Sex_F | Holdout subjects |
|---:|---:|---:|
| 0 | 0 | 43 |
| 0 | 1 | 33 |
| 1 | 0 | 117 |
| 1 | 1 | 50 |

The holdout IDs are saved, without labels or features, in outputs/holdout_ids.csv. The complementary development IDs are saved in outputs/development_ids.csv. Do not use the holdout to choose features, preprocessing, models, hyperparameters, or thresholds. Once the complete modeling approach is fixed using development-only cross-validation, evaluate it on the holdout once.

## Keyed data merge and dimensions

TRAIN_NEW connectivity, categorical metadata, quantitative metadata, and targets were merged only by participant_id. Every source has 1,213 non-null, unique IDs; all source key sets match exactly, with zero unmatched IDs. The development merge uses validated one-to-one joins and has zero missing merge matches. Original participant IDs are retained for traceability and are not predictors.

Development data shape including participant_id and both targets: **970 rows x 19,930 columns**. The predictor matrix contains **19,927 features**:

| Predictor block | Features |
|---|---:|
| Functional connectivity | 19,900 |
| Quantitative metadata | 18 |
| Coded categorical metadata | 9 |
| **Total predictors** | **19,927** |

The 2 targets and participant_id are kept outside that predictor count. This is approximately **20.5 predictors per development subject**, a high-dimensional setting.

## Development-only class distributions

| Target | Class 0 | Class 1 |
|---|---:|---:|
| ADHD_Outcome | 306 (31.5%) | 664 (68.5%) |
| Sex_F | 637 (65.7%) | 333 (34.3%) |

Joint development counts are 173 (0,0), 133 (0,1), 464 (1,0), and 200 (1,1). ADHD class 1 is the majority; Sex_F class 1 is the minority. These counts and all subsequent EDA are for the development partition only.

## Missing values

There are **912 missing metadata cells** among 26,190 development metadata values (3.48%). None of the 19,900 connectivity features is missing. The target columns are complete. Per-field development missing counts are:

| Metadata field | Missing | Rate |
|---|---:|---:|
| MRI_Track_Age_at_Scan | 280 | 28.9% |
| Barratt_Barratt_P2_Occ | 183 | 18.9% |
| Barratt_Barratt_P2_Edu | 161 | 16.6% |
| PreInt_Demos_Fam_Child_Race | 46 | 4.7% |
| PreInt_Demos_Fam_Child_Ethnicity | 39 | 4.0% |
| Barratt_Barratt_P1_Occ | 27 | 2.8% |
| ColorVision_CV_Score | 16 | 1.6% |
| Barratt_Barratt_P1_Edu | 14 | 1.4% |
| EHQ_EHQ_Total | 9 | 0.9% |
| Each of the 6 APQ_P_* scores | 9 each | 0.9% each |
| Each of the 8 SDQ_SDQ_* scores | 9 each | 0.9% each |
| MRI_Track_Scan_Location | 2 | 0.2% |
| Basic_Demos_Enroll_Year, Basic_Demos_Study_Site | 0 | 0% |

The largest gaps are MRI age and the second parent's education/occupation. Do not fill missing values globally before cross-validation. Fit median imputation for quantitative fields and most-frequent or explicit missing-category imputation for coded categorical fields inside each fold's training pipeline. Retain missingness indicators for high-missingness fields such as scan age as a development-only candidate, and compare that choice within cross-validation.

## Numerical and categorical feature distributions

The 18 quantitative fields include the EHQ laterality score, color vision score, APQ parenting scores, SDQ behavioral scores, and age at MRI. Their distributions are bounded, discrete, skewed, and often show floor or ceiling effects. For example, ColorVision_CV_Score has a strong ceiling at 14, while EHQ_EHQ_Total spans negative and positive handedness scores. The full field-level summaries are in outputs/eda_summary.json.

For an exploratory outlier screen, the 1.5 x IQR rule flagged observations in several quantitative fields. The largest counts include ColorVision_CV_Score (175), APQ_P_APQ_P_CP (105), and EHQ_EHQ_Total (93). These are screening flags, not proof of invalid measurements: the color score has a heavy ceiling at 14, and other fields are bounded questionnaire scores. No observations were deleted or clipped. Review flagged values against dictionary ranges before considering any correction.

The 9 coded categorical fields were plotted as categories rather than continuous values. In development, enrollment years are concentrated in 2017-2019; phenotypic testing sites are mainly codes 1 and 3; scan location is mainly codes 2 and 3. Parent education and occupation fields have discrete code distributions. Ethnicity, race, and second-parent fields include missing categories. Category codes should not be treated as evenly spaced numerical measurements.

For quantitative metadata, Spearman correlations show the strongest association between SDQ externalizing and SDQ hyperactivity (rho=0.907), followed by SDQ total difficulties with externalizing (rho=0.881). This redundancy is expected for related SDQ scales; it should be considered in model interpretation, but not resolved by selecting features before cross-validation. Among coded categories, Cramer's V is 0.512 for ethnicity and race and 0.501 for enrollment year and scan location. These are descriptive associations, not evidence of target leakage.

## Connectivity feature distributions and redundancy

All 19,900 development connectivity features are finite and non-constant. Across-subject standard deviations range from about 0.073 to 0.351. A deterministic sample of 250,000 feature values has mean 0.022 and standard deviation 0.251, with sampled range -0.779 to 0.938.

No exact duplicate connectivity feature columns were found among the 19,900 columns. A deterministic sample of 400 feature columns had no pair with absolute Pearson correlation at or above 0.90; its maximum sampled absolute correlation was 0.778. This is a bounded sample-based redundancy screen, not a full pairwise analysis of all 19,900 columns. The high-dimensional feature block still creates a substantial selection and overfitting risk when compared with 970 development subjects.

## Figures

All figures are saved under outputs/figures/ and are computed from development subjects only.

1. 01_adhd_outcome_distribution.png - Development ADHD class counts.
2. 01_sex_f_distribution.png - Development Sex_F class counts.
3. 03_metadata_missingness.png - Missing percentages for all 27 metadata predictors.
4. 04_quantitative_distributions.png - Histograms for the 18 quantitative fields.
5. 05_categorical_distributions.png - Count plots for the 9 coded categories.
6. 06_metadata_correlation.png - Spearman heatmap for quantitative features and Cramer's V heatmap for coded categories.
7. 07_connectivity_distribution.png - Sampled connectivity value distribution and across-subject feature variability.

Supplementary numerical tables are saved as outputs/metadata_missingness.csv, outputs/metadata_iqr_outliers.csv, outputs/quantitative_metadata_spearman_correlation.csv, outputs/categorical_metadata_cramers_v.csv, and outputs/connectivity_high_correlations_sample.csv. The JSON summary records the split, key checks, detailed distributions, and sampled connectivity analysis.

## Recommended fold-fitted preprocessing

1. Build X by excluding participant_id and both targets. Keep participant_id separately to preserve row identity and align eventual outputs.
2. Treat the 9 demographic/site/year/parent variables as categorical. Use an imputer that preserves missingness as a category or most-frequent category, followed by one-hot encoding with unknown-category handling.
3. Treat the 18 questionnaire/age/color measurements as quantitative. Fit median imputation within each training fold; consider missingness indicators for the fields with meaningful missingness. Do not remove IQR-flagged values automatically.
4. The connectivity block has no missing values. For scale-sensitive traditional models, standardize it using parameters learned only on the training fold. Keep categorical one-hot values unscaled or use a transformer designed for mixed data.
5. Put imputers, encoders, scalers, optional feature selection, and optional PCA inside a scikit-learn Pipeline/ColumnTransformer. Every transform must be refit independently inside each cross-validation training fold. Validation fold rows and the protected holdout may only be transformed with those fitted objects.
6. Start with the full feature groups and compare connectivity-only, metadata-only, and combined variants using the same development folds. Any supervised selector or dimensionality reduction must be fit within each fold. Given p >> n, prefer a conservative regularized method and report any reduction choices transparently.
7. Keep the 243 held-out subjects out of development cross-validation and all feature/model/threshold selection. Once the approach is frozen, fit preprocessing and the final model on development data, evaluate the holdout once, then retrain on all TRAIN_NEW labels for competition-test predictions. Do not fit transformations using held-out or competition-test feature distributions.

## Leakage risks and remaining work

- participant_id is a merge key only and must not enter X.
- ADHD_Outcome and Sex_F are targets only; no test labels were read.
- SDQ hyperactivity, total difficulties, and related behavior measures are target-proximal ADHD proxies. They are supplied predictors, not confirmed copies of the target. Compare metadata-only and connectivity-only variants and describe this limitation.
- Enrollment year, study site, and scan location may let models learn collection patterns rather than subject-level signal. Treat these as categorical and evaluate robustness with training-only splits where feasible.
- All preprocessing, feature filtering, PCA, resampling, and threshold selection must occur within training folds. Do not use development-wide fitted preprocessing before cross-validation.
- No unresolved issue blocks Phase 3. The holdout is fixed and ready; it must remain untouched until the final, frozen pipeline is evaluated once.

## Reproduction

From the nested Git repository root, run:

    python src/phase2_preprocessing_eda.py

The script uses seed 42, reads only TRAIN_NEW sources, writes holdout and development ID lists, validates keyed one-to-one merges, filters to development IDs before EDA, and saves the figures and summary outputs. It does not train classification models.
