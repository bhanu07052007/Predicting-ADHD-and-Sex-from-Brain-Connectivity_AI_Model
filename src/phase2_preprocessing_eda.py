"""Create the Phase 2 joint-stratified holdout and development-only EDA.

This script intentionally reads labels only from TRAIN_NEW/TRAINING_SOLUTIONS.xlsx.
The holdout is created and written before feature files are loaded. Every EDA
summary and figure is computed from development subjects only.
"""
from __future__ import annotations

import hashlib
import json
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.model_selection import train_test_split
from scipy.stats import chi2_contingency


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "Dataset"
OUTPUT = ROOT / "outputs"
FIGURES = OUTPUT / "figures"
SEED = 42
ID = "participant_id"
TARGETS = ["ADHD_Outcome", "Sex_F"]
CAT_PATH = DATA / "TRAIN_NEW" / "TRAIN_CATEGORICAL_METADATA_new.xlsx"
QUANT_PATH = DATA / "TRAIN_NEW" / "TRAIN_QUANTITATIVE_METADATA_new.xlsx"
TARGET_PATH = DATA / "TRAIN_NEW" / "TRAINING_SOLUTIONS.xlsx"
CONNECTOME_PATH = DATA / "TRAIN_NEW" / "TRAIN_FUNCTIONAL_CONNECTOME_MATRICES_new_36P_Pearson.csv"
NS = {
    "m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
}

CAT_FEATURES = [
    "Basic_Demos_Enroll_Year",
    "Basic_Demos_Study_Site",
    "PreInt_Demos_Fam_Child_Ethnicity",
    "PreInt_Demos_Fam_Child_Race",
    "MRI_Track_Scan_Location",
    "Barratt_Barratt_P1_Edu",
    "Barratt_Barratt_P1_Occ",
    "Barratt_Barratt_P2_Edu",
    "Barratt_Barratt_P2_Occ",
]
QUANT_FEATURES = [
    "EHQ_EHQ_Total",
    "ColorVision_CV_Score",
    "APQ_P_APQ_P_CP",
    "APQ_P_APQ_P_ID",
    "APQ_P_APQ_P_INV",
    "APQ_P_APQ_P_OPD",
    "APQ_P_APQ_P_PM",
    "APQ_P_APQ_P_PP",
    "SDQ_SDQ_Conduct_Problems",
    "SDQ_SDQ_Difficulties_Total",
    "SDQ_SDQ_Emotional_Problems",
    "SDQ_SDQ_Externalizing",
    "SDQ_SDQ_Generating_Impact",
    "SDQ_SDQ_Hyperactivity",
    "SDQ_SDQ_Internalizing",
    "SDQ_SDQ_Peer_Problems",
    "SDQ_SDQ_Prosocial",
    "MRI_Track_Age_at_Scan",
]


def read_xlsx(path: Path) -> dict[str, pd.DataFrame]:
    """Read simple value-only worksheets without installing an Excel engine."""
    with zipfile.ZipFile(path) as archive:
        shared: list[str] = []
        if "xl/sharedStrings.xml" in archive.namelist():
            root = ET.fromstring(archive.read("xl/sharedStrings.xml"))
            shared = [
                "".join(node.text or "" for node in item.findall(".//m:t", NS))
                for item in root.findall("m:si", NS)
            ]
        workbook = ET.fromstring(archive.read("xl/workbook.xml"))
        relationships = ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
        targets = {rel.attrib["Id"]: rel.attrib["Target"] for rel in relationships}
        sheets: dict[str, pd.DataFrame] = {}
        for sheet in workbook.findall("m:sheets/m:sheet", NS):
            target = targets[sheet.attrib["{" + NS["r"] + "}id"]]
            sheet_path = target.lstrip("/") if target.startswith("/") else "xl/" + target
            sheet_root = ET.fromstring(archive.read(sheet_path))
            rows: list[list[object]] = []
            for row in sheet_root.findall(".//m:sheetData/m:row", NS):
                values: list[object] = []
                for cell in row.findall("m:c", NS):
                    letters = "".join(ch for ch in cell.attrib["r"] if ch.isalpha())
                    column = 0
                    for letter in letters:
                        column = column * 26 + ord(letter.upper()) - 64
                    while len(values) < column:
                        values.append(None)
                    value_node = cell.find("m:v", NS)
                    value: object = value_node.text if value_node is not None else None
                    if cell.attrib.get("t") == "s" and value is not None:
                        value = shared[int(value)]
                    elif cell.attrib.get("t") == "inlineStr":
                        value = "".join(node.text or "" for node in cell.findall(".//m:t", NS))
                    elif value is not None:
                        try:
                            value = float(value)
                            if value.is_integer():
                                value = int(value)
                        except (TypeError, ValueError):
                            pass
                    values[column - 1] = value
                rows.append(values)
            width = max(map(len, rows), default=0)
            rows = [row + [None] * (width - len(row)) for row in rows]
            sheets[sheet.attrib["name"]] = pd.DataFrame(rows[1:], columns=rows[0] if rows else [])
        return sheets


def validate_ids(frame: pd.DataFrame, label: str) -> set[str]:
    if ID not in frame:
        raise ValueError(f"{label} is missing {ID}")
    if frame[ID].isna().any():
        raise ValueError(f"{label} has missing subject IDs")
    if frame[ID].duplicated().any():
        raise ValueError(f"{label} has duplicate subject IDs")
    return set(frame[ID].astype(str))


def save_figure(fig: plt.Figure, name: str) -> None:
    fig.savefig(FIGURES / name, dpi=180, bbox_inches="tight")
    plt.close(fig)


def plot_class_distribution(y: pd.Series, target: str, labels: dict[int, str]) -> dict[str, int]:
    counts = y.value_counts().reindex([0, 1], fill_value=0)
    fig, ax = plt.subplots(figsize=(6.5, 4.5))
    bars = ax.bar([labels[0], labels[1]], counts.values, color=["#5470a8", "#d07852"])
    ax.set(title=f"{target} distribution in development data", xlabel="Class", ylabel="Subjects")
    ax.bar_label(bars, fmt="%d", padding=3)
    ax.set_ylim(0, max(counts.values) * 1.16)
    save_figure(fig, "01_" + target.lower() + "_distribution.png")
    return {str(int(k)): int(v) for k, v in counts.items()}


def main() -> None:
    OUTPUT.mkdir(exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid", context="notebook")

    # The split is made from training IDs and target labels only, before loading
    # any metadata or connectome values for exploratory analysis.
    targets = next(iter(read_xlsx(TARGET_PATH).values()))
    targets[ID] = targets[ID].astype(str)
    if list(targets.columns) != [ID, *TARGETS]:
        raise ValueError(f"Unexpected target columns: {targets.columns.tolist()}")
    if targets[TARGETS].isna().any().any():
        raise ValueError("Training targets contain missing values")
    target_ids = validate_ids(targets, "TRAIN_NEW targets")
    target_combo = targets[TARGETS[0]].astype(int).astype(str) + "_" + targets[TARGETS[1]].astype(int).astype(str)
    joint_before = target_combo.value_counts().sort_index()
    if len(joint_before) != 4 or int(joint_before.min()) < 2:
        raise ValueError(f"Insufficient support for joint stratification: {joint_before.to_dict()}")

    dev_ids, holdout_ids = train_test_split(
        targets[ID].to_numpy(),
        test_size=0.20,
        random_state=SEED,
        stratify=target_combo.to_numpy(),
    )
    dev_id_set, holdout_id_set = set(dev_ids), set(holdout_ids)
    if dev_id_set & holdout_id_set or dev_id_set | holdout_id_set != target_ids:
        raise AssertionError("Development and holdout IDs do not form a disjoint full partition")
    holdout_target = targets.set_index(ID).loc[list(holdout_ids), TARGETS]
    holdout_joint = (
        holdout_target[TARGETS[0]].astype(int).astype(str)
        + "_"
        + holdout_target[TARGETS[1]].astype(int).astype(str)
    ).value_counts().sort_index()
    if len(holdout_joint) != 4 or int(holdout_joint.min()) < 1:
        raise ValueError(f"Holdout lacks one or more joint classes: {holdout_joint.to_dict()}")
    development_target = targets.set_index(ID).loc[list(dev_ids), TARGETS]
    development_joint = (
        development_target[TARGETS[0]].astype(int).astype(str)
        + "_"
        + development_target[TARGETS[1]].astype(int).astype(str)
    ).value_counts().sort_index()
    if len(development_joint) != 4 or int(development_joint.min()) < 1:
        raise ValueError(f"Development partition lacks one or more joint classes: {development_joint.to_dict()}")
    pd.DataFrame({ID: holdout_ids}).to_csv(OUTPUT / "holdout_ids.csv", index=False)
    pd.DataFrame({ID: dev_ids}).to_csv(OUTPUT / "development_ids.csv", index=False)

    # Load only TRAIN_NEW inputs. Verify complete key-set equality, then filter
    # every table to development IDs before joining feature values.
    categorical = next(iter(read_xlsx(CAT_PATH).values()))
    quantitative = next(iter(read_xlsx(QUANT_PATH).values()))
    connectome = pd.read_csv(CONNECTOME_PATH, dtype={ID: str}, low_memory=False)
    categorical[ID] = categorical[ID].astype(str)
    quantitative[ID] = quantitative[ID].astype(str)
    sources = {
        "categorical metadata": categorical,
        "quantitative metadata": quantitative,
        "connectivity": connectome,
        "targets": targets,
    }
    id_checks: dict[str, dict[str, int]] = {}
    for label, frame in sources.items():
        ids = validate_ids(frame, label)
        id_checks[label] = {
            "rows": int(len(frame)),
            "unique_ids": int(len(ids)),
            "unmatched_ids_vs_targets": int(len(ids ^ target_ids)),
        }
        if ids != target_ids:
            raise ValueError(f"{label} ID set does not match TRAIN_NEW targets")

    dev_key_frame = pd.DataFrame({ID: list(dev_ids)})
    merged = dev_key_frame.merge(
        connectome.loc[connectome[ID].isin(dev_id_set)],
        on=ID,
        how="left",
        validate="one_to_one",
        indicator="_connectome_match",
    )
    if not (merged["_connectome_match"] == "both").all():
        raise ValueError("Development IDs failed to match connectivity rows")
    merged = merged.drop(columns="_connectome_match")
    for label, frame in (("categorical metadata", categorical), ("quantitative metadata", quantitative)):
        merged = merged.merge(
            frame.loc[frame[ID].isin(dev_id_set)],
            on=ID,
            how="left",
            validate="one_to_one",
            indicator="_merge_match",
        )
        if not (merged["_merge_match"] == "both").all():
            raise ValueError(f"Development IDs failed to match {label}")
        merged = merged.drop(columns="_merge_match")
    merged = merged.merge(
        targets.loc[targets[ID].isin(dev_id_set)],
        on=ID,
        how="left",
        validate="one_to_one",
        indicator="_target_match",
    )
    if not (merged["_target_match"] == "both").all():
        raise ValueError("Development IDs failed to match targets")
    merged = merged.drop(columns="_target_match")
    if len(merged) != len(dev_ids) or merged[ID].nunique() != len(dev_ids):
        raise AssertionError("Unexpected development merge dimensions")

    conn_features = [col for col in connectome.columns if col != ID]
    missing_expected = set(CAT_FEATURES + QUANT_FEATURES + conn_features + TARGETS + [ID]) - set(merged.columns)
    if missing_expected:
        raise ValueError(f"Missing expected merged columns: {sorted(missing_expected)[:10]}")
    feature_columns = CAT_FEATURES + QUANT_FEATURES + conn_features
    if ID in feature_columns or any(target in feature_columns for target in TARGETS):
        raise AssertionError("ID or target was included in feature columns")

    # All analysis below uses merged development subjects only. Missing values
    # remain missing: no imputer, scaler, encoder, or feature selector is fitted.
    dev = merged
    summary: dict[str, object] = {
        "seed": SEED,
        "holdout_fraction": 0.20,
        "training_subjects": int(len(targets)),
        "holdout_subjects": int(len(holdout_ids)),
        "development_subjects": int(len(dev_ids)),
        "joint_target_counts_before_split": {str(k): int(v) for k, v in joint_before.items()},
        "joint_target_counts_development": {str(k): int(v) for k, v in development_joint.items()},
        "joint_target_counts_holdout": {str(k): int(v) for k, v in holdout_joint.items()},
        "development_merged_shape_including_id_and_targets": [int(x) for x in dev.shape],
        "development_predictor_count": int(len(feature_columns)),
        "predictor_counts": {
            "connectivity": int(len(conn_features)),
            "quantitative_metadata": len(QUANT_FEATURES),
            "coded_categorical_metadata": len(CAT_FEATURES),
        },
        "target_columns": TARGETS,
        "id_merge_checks": id_checks,
        "merge_relationships": "one_to_one; keyed exclusively by participant_id",
        "development_class_counts": {},
        "development_metadata_missingness": {},
        "development_metadata_summary": {},
        "development_metadata_iqr_outliers": {},
        "connectivity_analysis": {},
        "notes": [
            "EDA, missingness, correlations, and plots use development subjects only.",
            "No global imputation or other learned preprocessing was performed.",
            "No classification model was trained.",
            "No TEST data or TEST labels were read by this script.",
        ],
    }

    summary["development_class_counts"]["ADHD_Outcome"] = plot_class_distribution(
        dev["ADHD_Outcome"].astype(int), "ADHD_Outcome", {0: "Other / no ADHD", 1: "ADHD"}
    )
    summary["development_class_counts"]["Sex_F"] = plot_class_distribution(
        dev["Sex_F"].astype(int), "Sex_F", {0: "Male", 1: "Female"}
    )
    summary["development_joint_target_counts"] = {
        f"{int(a)}_{int(s)}": int(n)
        for (a, s), n in dev.groupby(TARGETS, observed=False).size().items()
    }

    metadata_features = CAT_FEATURES + QUANT_FEATURES
    missing_counts = dev[metadata_features].isna().sum()
    missingness = pd.DataFrame(
        {
            "feature": metadata_features,
            "kind": ["categorical"] * len(CAT_FEATURES) + ["quantitative"] * len(QUANT_FEATURES),
            "missing_count": [int(missing_counts[col]) for col in metadata_features],
            "missing_rate": [float(missing_counts[col] / len(dev)) for col in metadata_features],
        }
    ).sort_values(["kind", "missing_rate"], ascending=[True, False])
    missingness.to_csv(OUTPUT / "metadata_missingness.csv", index=False)
    summary["development_metadata_missingness"] = {
        "total_missing_cells": int(missing_counts.sum()),
        "possible_cells": int(len(dev) * len(metadata_features)),
        "rate": float(missing_counts.sum() / (len(dev) * len(metadata_features))),
        "by_feature": {str(k): int(v) for k, v in missing_counts.items() if v},
        "highest_missing_rate_features": missingness.head(8).to_dict(orient="records"),
    }
    fig, ax = plt.subplots(figsize=(14, 7))
    colors = ["#d07852" if kind == "categorical" else "#5470a8" for kind in missingness["kind"]]
    bars = ax.bar(missingness["feature"], missingness["missing_rate"] * 100, color=colors)
    ax.set(title="Missing metadata in development subjects", xlabel="Metadata feature", ylabel="Missing values (%)")
    ax.tick_params(axis="x", rotation=65, labelsize=8)
    ax.bar_label(bars, labels=[f"{v:.1f}%" for v in missingness["missing_rate"] * 100], padding=2, fontsize=7)
    ax.legend(
        handles=[
            plt.Rectangle((0, 0), 1, 1, color="#5470a8", label="Quantitative"),
            plt.Rectangle((0, 0), 1, 1, color="#d07852", label="Categorical code"),
        ],
        frameon=False,
    )
    ax.set_ylim(0, max(1.0, float(missingness["missing_rate"].max() * 100) * 1.18))
    save_figure(fig, "03_metadata_missingness.png")

    # Numerical distributions and IQR flags are descriptive only; flagged
    # values are not removed or winsorized.
    numeric_summary: dict[str, object] = {}
    outlier_summary: dict[str, object] = {}
    fig, axes = plt.subplots(3, 6, figsize=(18, 11))
    for ax, column in zip(axes.flat, QUANT_FEATURES):
        values = dev[column].dropna().astype(float)
        sns.histplot(values, bins=25, ax=ax, color="#5470a8")
        ax.set_title(column, fontsize=8)
        ax.set_xlabel("")
        ax.set_ylabel("Subjects" if ax in axes[:, 0] else "")
        if len(values):
            q1, q3 = values.quantile([0.25, 0.75])
            iqr = q3 - q1
            lower, upper = q1 - 1.5 * iqr, q3 + 1.5 * iqr
            flagged = int(((values < lower) | (values > upper)).sum())
            numeric_summary[column] = {
                "non_missing": int(len(values)),
                "missing": int(dev[column].isna().sum()),
                "min": float(values.min()),
                "q25": float(q1),
                "median": float(values.median()),
                "q75": float(q3),
                "max": float(values.max()),
                "mean": float(values.mean()),
                "std": float(values.std()),
            }
            outlier_summary[column] = {
                "iqr_lower": float(lower),
                "iqr_upper": float(upper),
                "flagged_count": flagged,
                "flagged_rate": float(flagged / len(values)),
            }
    for ax in axes.flat[len(QUANT_FEATURES):]:
        ax.remove()
    fig.suptitle("Quantitative metadata distributions (development only)", y=1.01)
    fig.tight_layout()
    save_figure(fig, "04_quantitative_distributions.png")
    summary["development_metadata_summary"]["quantitative"] = numeric_summary
    summary["development_metadata_iqr_outliers"] = outlier_summary
    pd.DataFrame.from_dict(outlier_summary, orient="index").rename_axis("feature").to_csv(
        OUTPUT / "metadata_iqr_outliers.csv"
    )

    category_summary: dict[str, object] = {}
    fig, axes = plt.subplots(3, 3, figsize=(16, 12))
    for ax, column in zip(axes.flat, CAT_FEATURES):
        series = dev[column].astype("object").where(dev[column].notna(), "Missing")
        counts = series.value_counts(dropna=False).sort_index(key=lambda idx: idx.map(str))
        category_summary[column] = {str(k): int(v) for k, v in counts.items()}
        sns.barplot(x=[str(k) for k in counts.index], y=counts.values, ax=ax, color="#d07852")
        ax.set_title(column, fontsize=8)
        ax.set_xlabel("")
        ax.set_ylabel("Subjects")
        ax.tick_params(axis="x", rotation=50, labelsize=7)
    fig.suptitle("Coded categorical metadata distributions (development only)", y=1.01)
    fig.tight_layout()
    save_figure(fig, "05_categorical_distributions.png")
    summary["development_metadata_summary"]["categorical"] = category_summary

    # Correlate quantitative metadata with Spearman rank correlation. Coded
    # categories are compared with Cramer's V because their numeric spacing is
    # not a measurement scale.
    corr = dev[QUANT_FEATURES].corr(method="spearman", min_periods=30)
    corr.to_csv(OUTPUT / "quantitative_metadata_spearman_correlation.csv")
    def cramers_v(left: pd.Series, right: pd.Series) -> float:
        left = left.astype("object").where(left.notna(), "Missing").astype(str)
        right = right.astype("object").where(right.notna(), "Missing").astype(str)
        table = pd.crosstab(left, right)
        if min(table.shape) < 2:
            return 0.0
        chi2 = chi2_contingency(table, correction=False)[0]
        n = int(table.to_numpy().sum())
        phi2 = chi2 / n
        rows, cols = table.shape
        corrected_phi2 = max(0.0, phi2 - ((cols - 1) * (rows - 1)) / max(n - 1, 1))
        corrected_rows = rows - ((rows - 1) ** 2) / max(n - 1, 1)
        corrected_cols = cols - ((cols - 1) ** 2) / max(n - 1, 1)
        denominator = min(corrected_cols - 1, corrected_rows - 1)
        return float(np.sqrt(corrected_phi2 / denominator)) if denominator > 0 else 0.0

    categorical_assoc = pd.DataFrame(
        np.eye(len(CAT_FEATURES)),
        index=CAT_FEATURES,
        columns=CAT_FEATURES,
        dtype=float,
    )
    for i, left in enumerate(CAT_FEATURES):
        for right in CAT_FEATURES[i + 1:]:
            value = cramers_v(dev[left], dev[right])
            categorical_assoc.loc[left, right] = value
            categorical_assoc.loc[right, left] = value
    categorical_assoc.to_csv(OUTPUT / "categorical_metadata_cramers_v.csv")
    fig, axes = plt.subplots(1, 2, figsize=(21, 10))
    sns.heatmap(corr, cmap="vlag", center=0, vmin=-1, vmax=1, square=True, ax=axes[0], cbar_kws={"label": "Spearman rho"})
    axes[0].set(title="Quantitative metadata")
    axes[0].tick_params(axis="x", rotation=75, labelsize=7)
    axes[0].tick_params(axis="y", labelsize=7)
    sns.heatmap(categorical_assoc, cmap="crest", vmin=0, vmax=1, square=True, ax=axes[1], cbar_kws={"label": "Cramer's V"})
    axes[1].set(title="Coded categorical metadata")
    axes[1].tick_params(axis="x", rotation=75, labelsize=7)
    axes[1].tick_params(axis="y", labelsize=7)
    fig.suptitle("Metadata association (development only)", y=1.01)
    save_figure(fig, "06_metadata_correlation.png")
    upper = corr.where(np.triu(np.ones(corr.shape), k=1).astype(bool)).stack()
    strong = upper[upper.abs() >= 0.80].sort_values(key=lambda x: x.abs(), ascending=False)
    summary["quantitative_metadata_high_correlations_abs_0_80"] = [
        {"feature_a": a, "feature_b": b, "spearman_rho": float(v)}
        for (a, b), v in strong.items()
    ]
    categorical_upper = categorical_assoc.where(
        np.triu(np.ones(categorical_assoc.shape), k=1).astype(bool)
    ).stack()
    summary["categorical_metadata_high_associations_cramers_v_ge_0_50"] = [
        {"feature_a": a, "feature_b": b, "cramers_v": float(v)}
        for (a, b), v in categorical_upper[categorical_upper >= 0.50].sort_values(ascending=False).items()
    ]

    # Analyze connectivity distributions using development rows only. The value
    # histogram uses a deterministic sample; summary ranges/variances use all
    # development rows. Correlations are estimated on a fixed 400-feature
    # sample to avoid constructing a 19,900 x 19,900 matrix.
    connectivity = dev[conn_features].to_numpy(dtype=np.float64, copy=True)
    rng = np.random.default_rng(SEED)
    cell_sample_size = min(250_000, connectivity.size)
    flat_positions = rng.choice(connectivity.size, size=cell_sample_size, replace=False)
    sampled_values = connectivity.ravel()[flat_positions]
    feature_std = connectivity.std(axis=0, ddof=1)
    feature_mean = connectivity.mean(axis=0)
    zero_var = np.flatnonzero(feature_std <= 1e-8)

    feature_count = min(400, connectivity.shape[1])
    selected = np.sort(rng.choice(connectivity.shape[1], size=feature_count, replace=False))
    corr_matrix = np.corrcoef(connectivity[:, selected], rowvar=False)
    pair_i, pair_j = np.triu_indices(feature_count, k=1)
    pair_corr = corr_matrix[pair_i, pair_j]
    high_mask = np.isfinite(pair_corr) & (np.abs(pair_corr) >= 0.95)
    high_pairs = sorted(
        (
            {
                "feature_a": conn_features[int(selected[i])],
                "feature_b": conn_features[int(selected[j])],
                "pearson_r": float(correlation),
            }
            for i, j, correlation in zip(pair_i[high_mask], pair_j[high_mask], pair_corr[high_mask])
        ),
        key=lambda row: abs(row["pearson_r"]),
        reverse=True,
    )
    all_pairs = sorted(
        (
            {
                "feature_a": conn_features[int(selected[i])],
                "feature_b": conn_features[int(selected[j])],
                "pearson_r": float(correlation),
            }
            for i, j, correlation in zip(pair_i, pair_j, pair_corr)
            if np.isfinite(correlation)
        ),
        key=lambda row: abs(row["pearson_r"]),
        reverse=True,
    )
    pd.DataFrame(high_pairs).to_csv(OUTPUT / "connectivity_high_correlations_sample.csv", index=False)

    # Candidate exact duplicate columns are screened by column hashes; hash
    # collisions are confirmed by comparing the underlying vectors.
    hashed: dict[bytes, list[int]] = {}
    for j in range(connectivity.shape[1]):
        digest = hashlib.blake2b(connectivity[:, j].tobytes(), digest_size=16).digest()
        hashed.setdefault(digest, []).append(j)
    exact_duplicate_groups = []
    for indices in hashed.values():
        if len(indices) > 1:
            unique_vectors: list[list[int]] = []
            for idx in indices:
                for group in unique_vectors:
                    if np.array_equal(connectivity[:, idx], connectivity[:, group[0]]):
                        group.append(idx)
                        break
                else:
                    unique_vectors.append([idx])
            exact_duplicate_groups.extend(group for group in unique_vectors if len(group) > 1)

    summary["connectivity_analysis"] = {
        "feature_count": int(connectivity.shape[1]),
        "subject_count": int(connectivity.shape[0]),
        "sampled_cells_for_value_distribution": int(cell_sample_size),
        "sampled_value_min": float(sampled_values.min()),
        "sampled_value_max": float(sampled_values.max()),
        "sampled_value_mean": float(sampled_values.mean()),
        "sampled_value_std": float(sampled_values.std(ddof=1)),
        "feature_mean_range": [float(feature_mean.min()), float(feature_mean.max())],
        "feature_std_range": [float(feature_std.min()), float(feature_std.max())],
        "constant_or_near_constant_features_std_le_1e_8": int(len(zero_var)),
        "exact_duplicate_feature_groups": [
            [conn_features[i] for i in group] for group in exact_duplicate_groups
        ],
        "correlation_sample_feature_count": int(feature_count),
        "correlation_cutoff_abs": 0.95,
        "high_correlated_sample_pair_count": int(len(high_pairs)),
        "sample_pair_count_abs_corr_ge_0_90": int(np.sum(np.abs(pair_corr) >= 0.90)),
        "maximum_sampled_abs_feature_correlation": float(np.nanmax(np.abs(pair_corr))),
        "highest_correlated_sample_pairs": all_pairs[:20],
        "correlation_sample_note": "Pearson correlations among 400 feature columns chosen by a fixed seed; not a full feature-pair scan.",
    }
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    sns.histplot(sampled_values, bins=70, stat="density", ax=axes[0], color="#5470a8")
    axes[0].set(title="Sampled connectivity values", xlabel="Pearson connectivity", ylabel="Density")
    sns.histplot(feature_std, bins=60, ax=axes[1], color="#d07852")
    axes[1].set(title="Across-subject SD by connectivity feature", xlabel="Feature standard deviation", ylabel="Feature count")
    fig.suptitle("Connectivity feature distribution and variability (development only)", y=1.02)
    fig.tight_layout()
    save_figure(fig, "07_connectivity_distribution.png")

    summary["files_written"] = [
        "outputs/holdout_ids.csv",
        "outputs/development_ids.csv",
        "outputs/metadata_missingness.csv",
        "outputs/metadata_iqr_outliers.csv",
        "outputs/quantitative_metadata_spearman_correlation.csv",
        "outputs/categorical_metadata_cramers_v.csv",
        "outputs/connectivity_high_correlations_sample.csv",
        "outputs/figures/01_adhd_outcome_distribution.png",
        "outputs/figures/02_sex_f_distribution.png",
        "outputs/figures/03_metadata_missingness.png",
        "outputs/figures/04_quantitative_distributions.png",
        "outputs/figures/05_categorical_distributions.png",
        "outputs/figures/06_metadata_correlation.png",
        "outputs/figures/07_connectivity_distribution.png",
    ]
    (OUTPUT / "eda_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
