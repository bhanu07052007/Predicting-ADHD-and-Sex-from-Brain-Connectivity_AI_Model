# Final quality audit

Audit date: 2026-12-05. The audit records the state of the submitted artifacts and the limits evidenced by the execution record.

| Area | Status | Evidence / note |
|---|---|---|
| Data split and leakage controls | PASS | Phase 2 saved a joint-label-stratified 243-person holdout and 970-person development set before modeling. TRAIN_OLD was not used. Test labels were not read. |
| Fold-local preprocessing | PASS | Imputation, encoding, scaling, connectivity variance filtering, and supervised feature selection are inside sklearn pipelines fitted per fold. |
| Model comparison and selection | PASS | Ten baseline/candidate rows plus a tuned combined logistic final row use common development folds. Metrics and selection rationale are in `model_comparison.md` and `outputs/table1.csv`. |
| Holdout evaluation | PASS | The selected model was evaluated once on the protected holdout. Scores and confusion matrices are in `final_results.md`, `outputs/table2.json`, and `outputs/model_run.json`. |
| Test submission | PASS | `outputs/submission.csv` has 304 predictions, sample order, and the two target columns. Test labels were not accessed. |
| Report | PASS | `CS24B1032_report.pdf` has 6 pages total (5 body pages plus references/declaration), extracts without replacement glyphs, includes the AI-use declaration, and was rendered for visual review. |
| Slides | PASS | `CS24B1032_slides.pdf` and editable `.pptx` have 6 slides at 16:9. Every slide was rendered and visually reviewed; the deck passed the local PPTX finalizer with an editable native Table 1 and chart. |
| Reproducibility | NEEDS ATTENTION | Two fresh-kernel notebook runs completed and reproduced results. The third modeling cell exceeded a 3,600-second timeout, so three successful full runs could not be confirmed. See `outputs/run_log.txt`. |
| Git and deliverable hygiene | PASS | Raw `Dataset/` is ignored and absent from the index. The staged-file review found no credentials or unnecessary large files. The final commit is pushed and `origin/main` matches local `main`. |
| CV estimate after tuning | NEEDS ATTENTION | C was selected using three of the same five folds used for the final model's reported CV row. This does not expose the holdout, but the CV estimate is selection-affected. Nested CV was not run within the available compute time. Disclosed in the report, slides, and model-comparison notes. |

## Numeric consistency checks

- The final model's CV project score is 0.695 +/- 0.017 in Table 1 and the run manifest (unrounded mean 0.6945277, sample SD 0.0165610).
- The protected holdout project score is 0.697, composed of ADHD weighted F1 0.788 and Sex_F weighted F1 0.606.
- Holdout confusion matrices are ADHD `[[44, 32], [41, 126]]` and Sex_F `[[118, 42], [34, 49]]`.
- The results table, report, slides, and final results documentation use these same values and definitions. Slide 2's chart is built from the three logistic modality rows in `outputs/table1.csv`; its labels match the table to three decimals.

## Open item

The execution gap is the incomplete third full notebook run caused by the recorded 3,600-second timeout. The first two runs are recorded as completed; this audit does not claim three successful runs. The separate CV selection-overlap limitation is documented and has not been corrected by rerunning model selection.
