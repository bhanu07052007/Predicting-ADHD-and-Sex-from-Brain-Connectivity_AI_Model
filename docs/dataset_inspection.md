# Phase 1: Dataset inspection

**Project:** Predicting ADHD and Sex from Brain Connectivity
**Repository root:** Predicting-ADHD-and-Sex-from-Brain-Connectivity_AI_Model/
**Dataset root:** Dataset/
**Scope:** Read-only inspection. TRAIN_NEW is the only training split inspected for modeling inputs/targets. TRAIN_OLD was not opened or used. The competition TEST features were inspected for structure, IDs, and missingness only; no test labels were read or used. No external labeled data was used.

## Project brief

../Final_Project_Brief.pdf is accessible and contains five pages. It requires a traditional ML pipeline for two binary targets, ADHD diagnosis (ADHD_Outcome) and sex (Sex_F), scored by the mean of their F1 scores with 2x sample weight for records where both targets equal 1 (subject to checking the competition Evaluation tab when modeling). Neural networks, pretrained models, external labeled data, and use of competition test labels are prohibited.

The brief requires a fixed-seed, stratified 20% holdout from the labeled training children, protected from model or threshold selection, plus shared cross-validation folds on the remaining 80%. All learned preprocessing must be fitted only on each training fold. It also requires reporting plain accuracies for context, weighted F1 and project score with fold standard deviations, a one-time held-out score with confusion matrices, and reproducible code/results. Slide, report, code, and reproducibility limits are described in the brief.

## Dataset inventory

Sizes are exact bytes from the local files. TRAIN_OLD entries are listed to make the inventory complete; they were not opened or used.

| Dataset file | Size (bytes) | Inspection status |
|---|---:|---|
| Dataset/Data Dictionary.xlsx | 20,565 | Inspected |
| Dataset/SAMPLE_SUBMISSION.xlsx | 16,937 | Inspected for required output columns only; its sample values are not labels |
| Dataset/TRAIN_NEW/TRAIN_CATEGORICAL_METADATA_new.xlsx | 75,345 | Inspected |
| Dataset/TRAIN_NEW/TRAIN_QUANTITATIVE_METADATA_new.xlsx | 134,272 | Inspected |
| Dataset/TRAIN_NEW/TRAIN_FUNCTIONAL_CONNECTOME_MATRICES_new_36P_Pearson.csv | 488,570,239 | Inspected |
| Dataset/TRAIN_NEW/TRAINING_SOLUTIONS.xlsx | 40,009 | Inspected for training targets |
| Dataset/TEST/TEST_CATEGORICAL.xlsx | 24,794 | Features/IDs only |
| Dataset/TEST/TEST_QUANTITATIVE_METADATA.xlsx | 39,302 | Features/IDs only |
| Dataset/TEST/TEST_FUNCTIONAL_CONNECTOME_MATRICES.csv | 117,173,709 | Features/IDs only |
| Dataset/TRAIN_OLD/TRAIN_CATEGORICAL_METADATA.xlsx | 74,291 | Not opened/used |
| Dataset/TRAIN_OLD/TRAIN_QUANTITATIVE_METADATA.xlsx | 136,322 | Not opened/used |
| Dataset/TRAIN_OLD/TRAIN_FUNCTIONAL_CONNECTOME_MATRICES.csv | 467,875,478 | Not opened/used |
| Dataset/TRAIN_OLD/TRAINING_SOLUTIONS.xlsx | 40,009 | Not opened/used |

## Files, targets, feature types, and sizes

TRAIN_NEW has 1,213 subjects. Each metadata workbook has one row per subject. Its categorical workbook has 10 columns: participant_id plus 9 coded categorical fields. Its quantitative workbook has 19 columns: participant_id plus 18 numeric scores/measurements. The connectome CSV has 19,901 columns: participant_id plus 19,900 numeric pairwise connectivity features. The targets are only in Dataset/TRAIN_NEW/TRAINING_SOLUTIONS.xlsx, which has 1,213 rows and the exact columns participant_id, ADHD_Outcome, and Sex_F.

The 9 categorical fields (stored as numeric codes) are:

- Basic_Demos_Enroll_Year, Basic_Demos_Study_Site
- PreInt_Demos_Fam_Child_Ethnicity, PreInt_Demos_Fam_Child_Race
- MRI_Track_Scan_Location
- Barratt_Barratt_P1_Edu, Barratt_Barratt_P1_Occ
- Barratt_Barratt_P2_Edu, Barratt_Barratt_P2_Occ

They should be treated as categories rather than assumed continuous or ordinal measurements. The dictionary describes enrollment year, testing site, ethnicity/race, scan location, and parent education/occupation.

The 18 quantitative fields are EHQ_EHQ_Total, ColorVision_CV_Score, APQ_P_APQ_P_CP, APQ_P_APQ_P_ID, APQ_P_APQ_P_INV, APQ_P_APQ_P_OPD, APQ_P_APQ_P_PM, APQ_P_APQ_P_PP, SDQ_SDQ_Conduct_Problems, SDQ_SDQ_Difficulties_Total, SDQ_SDQ_Emotional_Problems, SDQ_SDQ_Externalizing, SDQ_SDQ_Generating_Impact, SDQ_SDQ_Hyperactivity, SDQ_SDQ_Internalizing, SDQ_SDQ_Peer_Problems, SDQ_SDQ_Prosocial, and MRI_Track_Age_at_Scan. The dictionary identifies EHQ as laterality, ColorVision as a color vision test score, APQ as parenting scales, SDQ as Strengths and Difficulties scales, and the final field as age at MRI scan.

The 19,900 connectome feature names encode an upper-triangle pair of matrix indices (for example, 0throw_1thcolumn); the feature set ends at 198throw_199thcolumn. They are numeric Pearson connectivity values. Observed values were finite, with a range of approximately -0.8754 to 0.9590 in TRAIN_NEW and -0.9063 to 0.9835 in TEST.

TEST has 304 subjects and matching input schemas: 9 coded categorical fields, 18 quantitative fields, and 19,900 connectivity features. It has no target file in the inspected TEST directory. SAMPLE_SUBMISSION.xlsx indicates output columns participant_id, ADHD_Outcome, and Sex_F; its rows are template predictions, not ground-truth test labels.

## Data Dictionary

The workbook contains five sheets: Dictionary (34 rows, 7 columns), Instrument_Description (8 rows), EHQ (16 rows), APQ (43 rows), and SDQ (34 rows). The Dictionary sheet describes all predictor fields and the two targets. The instrument sheets give item-level response coding for EHQ, APQ, and SDQ. Categorical encodings and response labels are documented there; do not treat those numeric codes as measurements without justification.

The dictionary confirms:

- ADHD_Outcome: diagnosis target, 0=Other/None, 1=ADHD.
- Sex_F: sex target, 0=Male, 1=Female.
- Basic_Demos_Study_Site: phenotypic testing site; listed codes include Staten Island, MRV, Midtown, Harlem, and SI RUMC.
- MRI_Track_Scan_Location: scan location, distinct from phenotypic testing site.
- MRI_Track_Age_at_Scan: age when the MRI scan was taken.
- SDQ contains hyperactivity and total difficulties scales, among other behavioral measures.

## Subject IDs, merging, and duplicates

participant_id is the subject key in every feature and target source. Each source has no missing IDs, no duplicate IDs, and no duplicate full rows. Each split's sources contain identical sets of IDs: 1,213 in TRAIN_NEW and 304 in TEST.

**Row order is not a safe merge key.** The categorical and quantitative metadata rows are in the same order. In TRAIN_NEW, the solution rows and connectome rows are in different orders from metadata. In TEST, the three feature sources happen to share the same order, but the robust strategy remains keyed merging. Join using participant_id, enforce one-to-one validation, check exact key-set equality and expected row counts, then drop the ID from model predictors. Do not concatenate by row position.

## Missing values and duplicate counts

The two metadata workbooks have 27 predictors per subject. The connectome matrices and target sheet have no missing cells. Metadata missingness is:

| Source / field | Missing in TRAIN_NEW | Missing in TEST |
|---|---:|---:|
| Categorical: PreInt_Demos_Fam_Child_Ethnicity | 43 | 3 |
| Categorical: PreInt_Demos_Fam_Child_Race | 54 | 6 |
| Categorical: MRI_Track_Scan_Location | 3 | 0 |
| Categorical: Barratt_Barratt_P1_Edu | 15 | 1 |
| Categorical: Barratt_Barratt_P1_Occ | 31 | 1 |
| Categorical: Barratt_Barratt_P2_Edu | 198 | 36 |
| Categorical: Barratt_Barratt_P2_Occ | 222 | 42 |
| Quantitative: EHQ_EHQ_Total | 13 | 1 |
| Quantitative: ColorVision_CV_Score | 23 | 9 |
| Quantitative: each of the 6 APQ_P_* fields | 12 each | 15 each |
| Quantitative: each of the 8 SDQ_SDQ_* fields | 9 each | 30 each |
| Quantitative: MRI_Track_Age_at_Scan | 360 | 0 |

There are 1,115 missing metadata cells in TRAIN_NEW (3.4% of the 1,213 x 27 metadata values) and 459 in TEST (5.6% of its 304 x 27 metadata values). Notably, scan age is missing for 360 training subjects; second-parent education/occupation are also frequently absent. The target sheet has zero missing target values. All inspected feature/target tables have zero duplicate rows; their participant_id keys are complete and unique.

## Training target distributions

No class distribution is reported for TEST, because it has no labels and test labels must not be sought or inferred for inspection.

| Target | 0 | 1 |
|---|---:|---:|
| ADHD_Outcome | 382 (31.5%) | 831 (68.5%) |
| Sex_F | 797 (65.7%) | 416 (34.3%) |

Joint counts for stratifying on the two-label combination are:

| ADHD_Outcome | Sex_F | Subjects |
|---:|---:|---:|
| 0 | 0 | 216 |
| 0 | 1 | 166 |
| 1 | 0 | 581 |
| 1 | 1 | 250 |

The ADHD_Outcome=1 class is the majority. Sex_F=1 is the minority. The joint group with both targets equal to 1 contains 250 subjects and receives double sample weight under the brief's metric sketch.

## Potential leakage and validation risks

1. **Direct label leakage:** keep ADHD_Outcome and Sex_F strictly as targets from TRAINING_SOLUTIONS.xlsx; never include them in predictors. Do not search for or use test labels.
2. **Identifier leakage:** exclude participant_id from predictors. It is for joining and tracing rows, not a biological feature.
3. **Target-proximal questionnaire features:** SDQ hyperactivity, total difficulties, and related behavior scales may closely proxy clinical assessment of ADHD. They are supplied predictors, not confirmed duplicate labels, but their use can make an apparent ADHD result less attributable to brain connectivity. Report this risk and compare with a connectivity-only or metadata-only ablation during the modeling phase.
4. **Administrative/site shortcut and distribution shift:** training enrollment years span 2015-2020 and its listed testing sites are predominantly 1 and 3; competition test enrollment is predominantly 2022-2023 and its site codes are 4 and 5. Scan location also differs in frequency. A random within-training split may therefore overstate generalization to the competition test population. Report the required stratified holdout honestly and consider a site/year-aware robustness check using training data only; do not tune on test feature distributions.
5. **Preprocessing leakage:** imputation, scaling, category encoding, feature selection/PCA, resampling, and threshold selection must be fitted or selected within training folds only. Do not compute imputation values, scaling parameters, or feature-selection rankings using validation or held-out rows.
6. **Small sample, high dimension:** 19,900 connectome features with 1,213 labeled subjects creates a high-dimensional setting. Aggressive feature selection outside the fold or trying many choices against the protected holdout would inflate estimates.

## Recommended preprocessing and merge plan

1. Load only TRAIN_NEW for labeled training inputs and labels. Load TEST as unlabeled inputs only. Keep TRAIN_OLD excluded.
2. For each split, validate the participant_id key in each source (non-null and unique), compare ID sets, then merge one-to-one by key. Assert 1,213 training rows and 304 test rows after the respective joins. Align columns by names and sort/restore rows by a documented ID order only after joining.
3. Separate target columns from features before any transform. Preserve IDs in a sidecar for audit/output; exclude them from all model matrices. Check feature column names match between train and test.
4. Before fitting models, reserve the brief-required 20% training holdout using a fixed seed and stratification that preserves the four joint target groups. Keep it untouched for model, feature, threshold, and preprocessing choices. On the remaining rows, use the same stratified folds for every candidate; fold stratification can use the four ADHD_Outcome/Sex_F combinations.
5. Use a fold-fitted ColumnTransformer/pipeline. Impute numeric scores (for example, training-fold median) and coded categories (training-fold most frequent or an explicit missing category); one-hot encode categorical codes with unknown-category handling. Scale continuous scores and connectivity features for scale-sensitive estimators. Fit every step on each fold's training partition only, then apply it to that fold's validation rows. For the final held-out score, refit the full pipeline on the 80% development partition and evaluate once.
6. Start with conventional, regularized models suitable for 19,900 predictors and a small sample. Compare connectivity-only, questionnaire/demographic-only, and combined inputs to reveal proxy effects. Handle imbalance with class weights or training-fold resampling; choose thresholds only in development cross-validation. Implement the brief's weighted two-target score once and use it consistently; keep accuracy as context.
7. After all choices are fixed and the holdout is scored once, refit on all labeled TRAIN_NEW rows for competition-test predictions. Apply only transformations learned from labeled training data. Never fit or tune using test labels or test-set statistics.

## Phase 1 outcome and remaining issue

The required local brief and dataset files are accessible. The data has complete, unique subject keys and no duplicate rows; the main practical issues are missing metadata, a large feature-to-subject ratio, target-proximal SDQ measures, and substantial train/test year/site differences. No blocker prevents Phase 1 from being completed. Model training and score generation are intentionally not part of this inspection.
