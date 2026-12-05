# Final compliance audit

Audit date: 2026-12-05. Statuses below use only `PASS`, `FAIL`, or `NEEDS ATTENTION`. The compliance percentage is the count of PASS rows divided by the 22 listed checks; a NEEDS ATTENTION item does not count as passed.

| Requirement | Status | Evidence (file/location) | Required correction |
|---|---|---|---|
| Presentation has 5–7 slides | PASS | `CS24B1032_slides.pdf`, 6 pages; `CS24B1032_slides.pptx`, 6 editable slides | — |
| Presentation uses 16:9 | PASS | `CS24B1032_slides.pdf`, each page 960 × 540 pt; editable deck 1280 × 720 px | — |
| Report has 4–6 pages | PASS | `CS24B1032_report.pdf`, 6 pages total: 5 project pages plus references/declaration | — |
| Complete run package is present | PASS | `run_all.ipynb`, `requirements.txt`, `README.md`, `src/phase2_preprocessing_eda.py`, `src/modeling.py` | — |
| Three independent full notebook runs complete | NEEDS ATTENTION | `outputs/run_log.txt`: two fresh-kernel runs completed with matching results; Run 3 timed out in the modeling cell after 3,600 seconds | A third fresh-kernel run needs more available compute time; it is not claimed as successful |
| Table 1 reports common-fold mean and standard deviation | PASS | `outputs/table1.csv`; report Table 1; slide 4 | — |
| Table 2 reports final held-out evaluation | PASS | `outputs/table2.json`; report Table 2; slide 6 | — |
| Required figures and confusion matrices are included | PASS | Report Figures 1–3 and Tables 1–2; slide 2 modality chart; slide 6 confusion matrices | — |
| Official weighted F1 project metric is correct | PASS | `src/modeling.py`, `project_score()`; `docs/model_comparison.md` | — |
| Accuracy is reported separately for both targets | PASS | `outputs/table1.csv`, `outputs/table2.json`; report and slides | — |
| Holdout is a fixed-seed, joint-label-stratified 20% split | PASS | `outputs/holdout_ids.csv`, `outputs/development_ids.csv`; `src/phase2_preprocessing_eda.py`; seed 42 | — |
| Holdout is excluded from selection and tuning | PASS | `src/modeling.py`, development candidate/tuning path followed by one holdout evaluation | — |
| TEST labels are not accessed | PASS | `src/modeling.py`, `load_sources()` loads TEST predictors only; `outputs/submission.csv` | — |
| No neural nets, pretrained models, or outside labeled data | PASS | `src/modeling.py`; local data inventory in `docs/dataset_inspection.md` | — |
| Preprocessing and feature selection fit only on training folds | PASS | `src/modeling.py`, `make_preprocessor()` used inside each model pipeline | — |
| Candidate comparisons use identical CV folds | PASS | `src/modeling.py`, one shared `StratifiedKFold` split list | — |
| Joins use participant_id and IDs are not predictors | PASS | `src/phase2_preprocessing_eda.py`, `src/modeling.py`, `load_sources()` and feature selection | — |
| Seeds and library versions are documented | PASS | `requirements.txt`, `README.md`, `outputs/model_run.json`, `outputs/run_log.txt` | — |
| Report, slides, charts, and outputs agree numerically | PASS | Report extraction, slide PDF extraction, `outputs/table1.csv`, `outputs/table2.json`; visually reviewed rendered pages | — |
| Named final deliverables exist | PASS | Report PDF, slide PDF/PPTX, notebook, requirements, README, submission, Table 1, holdout IDs, run log, figures, Phase 1/2 docs, and this audit | — |
| Raw competition dataset stays out of Git | PASS | `.gitignore` excludes `Dataset/`; verified with `git check-ignore` and staged-file review | — |
| Final changes are committed and pushed to the existing remote | NEEDS ATTENTION | Git verification is pending in this audit file until the final push and remote hash check finish | Complete the requested commit/push and record the verified hash here |

## Additional model-quality note

The final model's C values were chosen using the first three of the same five shared folds used for the final CV row. The protected holdout remained isolated, but the CV estimate is selection-affected. A nested-CV estimate was not run within the available compute time. This limitation is disclosed in `docs/model_comparison.md`, `docs/final_results.md`, the report, and slide 5; it is separate from the explicit brief checklist above.

## Student and declaration details

Student name: A. Bhanu Venkata Naga Sai. Roll number: CS24B1032. The report includes an AI-use declaration that identifies OpenAI Codex assistance and asks the student to review and understand the submitted work.

## Compliance percentage

Current: 20 of 22 checklist items passed (90.9%); the third full run and GitHub delivery remain open. Update this line after the final push.
