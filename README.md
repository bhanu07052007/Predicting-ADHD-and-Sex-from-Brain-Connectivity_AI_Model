# Predicting ADHD and Sex from Brain Connectivity
1. Use Python 3.13.5, keep the competition files in `Dataset/`, and run `pip install -r requirements.txt`.
2. Open `run_all.ipynb` from this repository root and run every cell top to bottom (or run `python src/modeling.py` after the Phase 2 split exists).
3. The fixed random seed is **42**; the notebook creates the holdout, cross-validation tables, figures, holdout evaluation, and competition submission.
4. `Dataset/` is local input data and is excluded from Git; no TRAIN_OLD labels or competition test labels are used.
