# Predicting ADHD and Sex from Brain Connectivity

### Machine Learning | Brain Connectivity Analysis | Classification | Ensemble Learning

A Machine Learning project that predicts ADHD diagnosis and biological sex using resting-state brain connectivity features and participant metadata from the WiDS Datathon 2025 dataset.

The project explores high-dimensional functional connectivity data, feature preprocessing, dimensionality reduction, multiple classification algorithms, nested cross-validation, and target-specific ensemble learning.

---

## 1. Project Overview

The objective of this project is to develop machine learning models capable of predicting two binary targets:

- **ADHD_Outcome:** Predict whether a participant has a recorded ADHD diagnosis.
- **Sex_F:** Predict the participant's recorded sex (Female/Male).

The project combines two major feature groups:

1. **Participant Metadata:** Demographic information, questionnaire scores, assessment results, and other participant characteristics.
2. **Brain Connectivity Features:** Pearson correlation-based functional connectivity measurements obtained from resting-state fMRI data.

The primary challenge is working with high-dimensional connectivity data while maintaining reliable model evaluation and avoiding data leakage.

### Key Project Statistics

| Parameter | Details |
|---|---|
| Dataset | WiDS Datathon 2025 |
| Labelled Participants | 1,213 |
| Competition Test Participants | 304 |
| Connectivity Features | 19,900 |
| Quantitative Metadata Features | 18 |
| Categorical Metadata Features | 9 |
| Prediction Targets | 2 |
| Development Participants | 970 |
| Protected Holdout Participants | 243 |
| Random Seed | 42 |

---

## 2. Technologies Used

### Programming Language
- Python 3.10.11

### Data Processing
- NumPy
- Pandas
- OpenPyXL

### Machine Learning
- Scikit-learn
- CatBoost
- SciPy

### Data Visualization
- Matplotlib
- Seaborn

### Development Environment
- Jupyter Notebook
- JupyterLab
- Git
- GitHub

---

## 3. Machine Learning Workflow

The project follows a structured machine learning pipeline.

### Step 1: Data Collection and Understanding

The dataset contains three major feature groups:

| Feature Group | Description |
|---|---|
| Categorical Metadata | Demographic, site and family-related information |
| Quantitative Metadata | Questionnaire and assessment scores |
| Functional Connectivity | Pearson correlation values between 200 brain regions |

The participant identifier (`participant_id`) is used to align records across different files.

It is excluded from model predictors.

### Step 2: Data Preprocessing

Different preprocessing strategies are applied to different feature types.

**Categorical Features**
- Explicit missing-value category.
- One-hot encoding.
- Handling of previously unseen categories.

**Quantitative Features**
- Median imputation.
- Standardization.

**Connectivity Features**
- Median imputation.
- Standardization.
- Dimensionality reduction using Randomized PCA.

All learned preprocessing transformations are fitted within the appropriate training partitions to prevent data leakage.

### Step 3: Exploratory Data Analysis

The project investigates:

- Class distributions.
- Missing-value patterns.
- Feature characteristics.
- Participant subgroup distributions.
- Potential metadata shortcuts.
- Connectivity feature properties.

Visualizations and statistical summaries are generated during the analysis.

### Step 4: Baseline Model Development

Multiple machine learning algorithms are evaluated.

| Algorithm | Purpose |
|---|---|
| Logistic Regression | Linear classification baseline |
| Support Vector Machine | Nonlinear classification |
| Random Forest | Tree-based ensemble learning |
| CatBoost | Gradient boosting |
| SGD Classifier | Classification using standardized raw connectivity features |
| Dummy Classifier | Baseline comparison |

The models are evaluated independently for both prediction targets.

### Step 5: Feature Ablation and Optimization

Experiments investigate the contribution of different feature groups.

Three configurations are compared:

- Metadata only.
- Connectivity only.
- Combined metadata and connectivity.

PCA configurations with different component counts are also evaluated.

Additional experiments explore:

- Class weighting.
- Threshold optimization.
- Hyperparameter selection.
- Nested cross-validation.
- Target-specific model selection.

### Step 6: Ensemble Learning

A target-specific soft-voting ensemble is developed.

Instead of using the same model for both targets, different models are combined based on their performance.

**ADHD Prediction**

- Random Forest: 25% voting weight.
- CatBoost: 75% voting weight.
- Decision threshold: 0.35.

**Sex Prediction**

- Logistic Regression: 75% voting weight.
- SGD Classifier: 25% voting weight.
- Decision threshold: 0.10.

The final prediction is obtained by combining model probabilities using their respective voting weights.

---

## 4. Validation Strategy

A structured validation strategy is used to evaluate model performance.

- Random seed: 42.
- Development/Holdout split: 80:20.
- Outer cross-validation: 5 folds.
- Inner cross-validation: 3 folds.

The holdout dataset is isolated before exploratory analysis and model selection.

Nested cross-validation is used to compare different model configurations and optimize prediction thresholds.

The final ensemble configuration is selected using development data and evaluated separately on the protected holdout.

This approach helps reduce data leakage and provides a more reliable evaluation of the selected model.

---

## 5. Experimental Results

### Cross-Validation Results

The final ensemble achieved the following mean performance across five outer validation folds:

| Metric | Score |
|---|---:|
| ADHD Weighted F1 | 0.866 |
| Sex Weighted F1 | 0.658 |
| Overall Project Score | 0.762 ± 0.014 |
| ADHD Accuracy | 0.738 |
| Sex Accuracy | 0.537 |

### Protected Holdout Results

The frozen ensemble was evaluated on 243 previously reserved participants.

| Metric | Score |
|---|---:|
| ADHD Weighted F1 | 0.849 |
| Sex Weighted F1 | 0.739 |
| Overall Project Score | 0.794 |
| ADHD Accuracy | 0.716 |
| Sex Accuracy | 0.700 |

The overall project score is the arithmetic mean of the two sample-weighted F1 scores.

Female participants with ADHD receive double sample weight under the project scoring implementation.

### Important Observation

The ADHD model achieved high recall but relatively low specificity on the protected holdout.

This indicates a considerable false-positive burden.

Therefore, the reported results should be interpreted as dataset-specific experimental findings rather than clinical diagnostic performance.

---

## 6. Reproducibility

Reproducibility is an important part of this project.

The final pipeline was executed three times in fresh notebook kernels.

Results:

- Three successful executions.
- Identical full-precision project scores.
- Identical holdout prediction hashes.
- Identical competition prediction hashes.
- Maximum absolute score difference: 0.

The random seed and frozen model configuration are maintained to support consistent execution.

---

## 7. Project Structure

```text
Predicting-ADHD-and-Sex-from-Brain-Connectivity/
│
├── widsdatathon2025/
│   ├── TRAIN_NEW/
│   │   ├── TRAINING_SOLUTIONS.xlsx
│   │   ├── TRAIN_CATEGORICAL_METADATA_new.xlsx
│   │   ├── TRAIN_QUANTITATIVE_METADATA_new.xlsx
│   │   └── TRAIN_FUNCTIONAL_CONNECTOME_MATRICES_new_36P_Pearson.csv
│   │
│   ├── TEST/
│   │   ├── TEST_CATEGORICAL.xlsx
│   │   ├── TEST_QUANTITATIVE_METADATA.xlsx
│   │   └── TEST_FUNCTIONAL_CONNECTOME_MATRICES.csv
│   │
│   ├── Data Dictionary.xlsx
│   └── SAMPLE_SUBMISSION.xlsx
│
├── outputs/
│   ├── figures/
│   ├── classification_diagnostics.csv
│   ├── class_distribution.csv
│   ├── model_configurations.json
│   ├── final_model_config.json
│   ├── holdout_metrics_full_precision.json
│   ├── submission.csv
│   └── reproducibility_check.json
│
├── src/
│   ├── frozen_model_v1.json
│   └── run_reproducibility.py
│
├── run_all.ipynb
├── requirements.txt
└── README.md
```

**Note:** The dataset is not included in this repository and must be obtained separately. The outputs directory is generated during execution. The structure above illustrates the intended local project organization.

---

## 8. Installation and Setup

### Prerequisites

- Python 3.10.11
- pip
- Jupyter Notebook or JupyterLab
- Git

### Step 1: Clone the Repository

```bash
git clone YOUR_GITHUB_REPOSITORY_LINK
```

```bash
cd Predicting-ADHD-and-Sex-from-Brain-Connectivity
```

### Step 2: Create a Virtual Environment

```bash
python -m venv venv
```

Activate the environment.

**Windows:**

```bash
venv\Scripts\activate
```

**Linux/macOS:**

```bash
source venv/bin/activate
```

### Step 3: Install Dependencies

```bash
python -m pip install --upgrade pip
```

```bash
python -m pip install -r requirements.txt
```

The requirements file contains pinned package versions used for the project experiments.

---

## 9. Dataset Setup

Obtain the WiDS Datathon 2025 dataset separately.

Dataset source:

https://www.kaggle.com/competitions/widsdatathon2025

Place the downloaded files in the following structure:

```text
widsdatathon2025/
    TRAIN_NEW/
    TEST/
    Data Dictionary.xlsx
    SAMPLE_SUBMISSION.xlsx
```

Ensure all filenames match the expected names in the project notebook.

The training files must contain matching participant identifiers.

The notebook validates participant IDs and aligns records using `participant_id`, rather than assuming that rows appear in the same order.

Do not upload restricted competition data or participant-level records to a public repository.

---

## 10. Running the Project

Run all commands from the project root directory.

### Execute the Complete Notebook

```bash
python -m nbconvert --to notebook --execute --ExecutePreprocessor.timeout=2400 --output run_all_executed run_all.ipynb
```

This executes the complete machine learning workflow, including preprocessing, model evaluation, ensemble selection and final inference.

### Verify Reproducibility

```bash
python src/run_reproducibility.py
```

The reproducibility runner executes fresh notebook runs and checks prediction consistency against the recorded reference results.

### Run Using JupyterLab

```bash
jupyter lab
```

Open `run_all.ipynb` and execute the notebook cells.

---

## 11. Limitations

Although the project demonstrates a structured machine learning workflow, several limitations remain:

- The dataset contains a relatively small number of labelled participants compared with the number of connectivity features.
- Acquisition-site and recruitment-related differences may influence model generalization.
- ADHD predictions exhibit a substantial false-positive burden.
- Performance on an independently collected dataset has not been established.
- The models are not intended for clinical diagnosis.
- Further investigation of subgroup performance and prediction thresholds is required.

---

## 12. Future Improvements

Potential improvements include:

- Testing on independent brain connectivity datasets.
- Exploring site-grouped validation.
- Investigating alternative dimensionality reduction techniques.
- Improving prediction calibration.
- Evaluating additional ensemble strategies.
- Studying subgroup performance and generalization.
- Investigating more effective approaches to high-dimensional feature selection.

---

## 13. Contributors

- **A. Bhanu Venkata Naga Sai** — CS24B1032
- **L. Shashank Reddy** — CS24B1010
- **B. Pardhu Yadav** — CS24B1051

---

## 14. Acknowledgements

- WiDS Datathon 2025 for the brain connectivity dataset.
- Healthy Brain Network and Reproducible Brain Charts research initiatives.
- PRML course faculty for project guidance.

---

## 15. Disclaimer

This project is developed for academic and machine learning research purposes.

The predictions represent experimental results obtained from the available dataset and must not be interpreted as medical advice or used as a substitute for professional clinical assessment.
```

## 3. Three things to do before publishing

1. Replace `YOUR_GITHUB_REPOSITORY_LINK` with your actual repository URL.
2. Keep the original `requirements.txt`, `run_all.ipynb` and `src` directory in GitHub.
3. Do not upload the original dataset or private participant-level evaluation files publicly.

**My recommendation:** This README is suitable for your GitHub portfolio. It explains not only what you built, but also why you chose particular models, how you evaluated them and what limitations you discovered.

One particularly important point for interviews: be prepared to explain why your ADHD model has high recall but low specificity. That is a meaningful ML discussion, not something you should hide.
