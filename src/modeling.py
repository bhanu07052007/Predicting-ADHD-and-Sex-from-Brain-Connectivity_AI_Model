"""Phase 3-8 traditional ML pipeline for the WiDS ADHD/sex project.

All estimators are fitted in shared development folds. Learned preprocessing,
variance filtering and supervised feature selection live inside each model
pipeline. TRAIN_OLD is never opened; TEST is loaded as unlabeled features only.
"""
from __future__ import annotations

import json
import warnings
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from phase2_preprocessing_eda import SEED, read_xlsx as read_sheets
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.feature_selection import SelectKBest, VarianceThreshold, f_classif
from sklearn.impute import SimpleImputer
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from sklearn.model_selection import StratifiedKFold, GridSearchCV
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.svm import LinearSVC, SVC
from sklearn.ensemble import VotingClassifier
from sklearn.linear_model import LogisticRegression

ROOT = Path(__file__).resolve().parents[1]
DATA, OUT = ROOT / "Dataset", ROOT / "outputs"
FIG = OUT / "figures"
ID = "participant_id"
TARGETS = ["ADHD_Outcome", "Sex_F"]
CAT = ["Basic_Demos_Enroll_Year", "Basic_Demos_Study_Site", "PreInt_Demos_Fam_Child_Ethnicity",
       "PreInt_Demos_Fam_Child_Race", "MRI_Track_Scan_Location", "Barratt_Barratt_P1_Edu",
       "Barratt_Barratt_P1_Occ", "Barratt_Barratt_P2_Edu", "Barratt_Barratt_P2_Occ"]
NUM = ["EHQ_EHQ_Total", "ColorVision_CV_Score", "APQ_P_APQ_P_CP", "APQ_P_APQ_P_ID",
       "APQ_P_APQ_P_INV", "APQ_P_APQ_P_OPD", "APQ_P_APQ_P_PM", "APQ_P_APQ_P_PP",
       "SDQ_SDQ_Conduct_Problems", "SDQ_SDQ_Difficulties_Total", "SDQ_SDQ_Emotional_Problems",
       "SDQ_SDQ_Externalizing", "SDQ_SDQ_Generating_Impact", "SDQ_SDQ_Hyperactivity",
       "SDQ_SDQ_Internalizing", "SDQ_SDQ_Peer_Problems", "SDQ_SDQ_Prosocial", "MRI_Track_Age_at_Scan"]


def project_score(y_adhd, y_sex, p_adhd, p_sex):
    """Brief's official weighted average of the two binary F1 scores."""
    w = 1 + ((np.asarray(y_adhd) == 1) & (np.asarray(y_sex) == 1))
    f1_adhd = f1_score(y_adhd, p_adhd, sample_weight=w, zero_division=0)
    f1_sex = f1_score(y_sex, p_sex, sample_weight=w, zero_division=0)
    return float((f1_adhd + f1_sex) / 2)


def weighted_f1_pair(y_a, y_s, p_a, p_s):
    w = 1 + ((np.asarray(y_a) == 1) & (np.asarray(y_s) == 1))
    return (float(f1_score(y_a, p_a, sample_weight=w, zero_division=0)),
            float(f1_score(y_s, p_s, sample_weight=w, zero_division=0)))


def read_xlsx(path: Path) -> pd.DataFrame:
    # Reuse the small value-only XLSX reader from Phase 2 (does not require an
    # Excel process and preserves the existing audited merge logic).
    return next(iter(read_sheets(path).values()))


def load_sources():
    targets = read_xlsx(DATA / "TRAIN_NEW" / "TRAINING_SOLUTIONS.xlsx")
    cats = read_xlsx(DATA / "TRAIN_NEW" / "TRAIN_CATEGORICAL_METADATA_new.xlsx")
    nums = read_xlsx(DATA / "TRAIN_NEW" / "TRAIN_QUANTITATIVE_METADATA_new.xlsx")
    conn = pd.read_csv(DATA / "TRAIN_NEW" / "TRAIN_FUNCTIONAL_CONNECTOME_MATRICES_new_36P_Pearson.csv",
                       dtype={ID: str}, low_memory=False)
    holdout_ids = pd.read_csv(OUT / "holdout_ids.csv")[ID].astype(str)
    dev_ids = pd.read_csv(OUT / "development_ids.csv")[ID].astype(str)
    for frame in (targets, cats, nums):
        frame[ID] = frame[ID].astype(str)
    if conn[ID].duplicated().any() or targets[ID].duplicated().any():
        raise ValueError("Duplicate participant_id detected")
    train = targets.merge(cats, on=ID, validate="one_to_one").merge(nums, on=ID, validate="one_to_one").merge(conn, on=ID, validate="one_to_one")
    if set(train[ID]) != set(holdout_ids) | set(dev_ids) or set(holdout_ids) & set(dev_ids):
        raise ValueError("Saved split IDs do not match TRAIN_NEW")
    # Keep the original audited split membership and order.
    dev = train.set_index(ID).loc[dev_ids].reset_index()
    hold = train.set_index(ID).loc[holdout_ids].reset_index()
    testdir = DATA / "TEST"
    tc = read_xlsx(testdir / "TEST_CATEGORICAL.xlsx")
    tn = read_xlsx(testdir / "TEST_QUANTITATIVE_METADATA.xlsx")
    tx = pd.read_csv(testdir / "TEST_FUNCTIONAL_CONNECTOME_MATRICES.csv", dtype={ID: str}, low_memory=False)
    test = tc.merge(tn, on=ID, validate="one_to_one").merge(tx, on=ID, validate="one_to_one")
    return dev, hold, test


def make_preprocessor(config: str, connectivity_columns=None):
    if config == "metadata":
        transformers = [("num", Pipeline([("impute", SimpleImputer(strategy="median", add_indicator=True)), ("scale", StandardScaler())]), NUM),
                        ("cat", Pipeline([("impute", SimpleImputer(strategy="most_frequent")), ("onehot", OneHotEncoder(handle_unknown="ignore"))]), CAT)]
    elif config == "connectivity":
        conncols = connectivity_columns
        transformers = [("conn", Pipeline([("variance", VarianceThreshold(1e-8)), ("impute", SimpleImputer(strategy="median")),
                                            ("scale", StandardScaler()), ("select", SelectKBest(f_classif, k=300))]), conncols)]
    else:
        conncols = connectivity_columns
        transformers = [("num", Pipeline([("impute", SimpleImputer(strategy="median", add_indicator=True)), ("scale", StandardScaler())]), NUM),
                        ("cat", Pipeline([("impute", SimpleImputer(strategy="most_frequent")), ("onehot", OneHotEncoder(handle_unknown="ignore"))]), CAT),
                        ("conn", Pipeline([("variance", VarianceThreshold(1e-8)), ("impute", SimpleImputer(strategy="median")),
                                            ("scale", StandardScaler()), ("select", SelectKBest(f_classif, k=300))]), conncols)]
    return ColumnTransformer(transformers, remainder="drop", sparse_threshold=0.25)


def as_model_frame(frame: pd.DataFrame, conncols: list[str], config: str) -> pd.DataFrame:
    columns = (CAT + NUM if config == "metadata" else conncols if config == "connectivity" else CAT + NUM + conncols)
    return frame[columns]


def candidate_rows(Xdev: pd.DataFrame, Ydev: pd.DataFrame, conncols: list[str], folds):
    """Shared-fold CV. Predictions are paired across targets before scoring."""
    specs = [
        ("Dummy (most frequent)", "combined", DummyClassifier(strategy="most_frequent"), 0),
        ("Logistic Regression (metadata)", "metadata", LogisticRegression(C=0.1, class_weight="balanced", max_iter=1000, random_state=SEED), 2000),
        ("Logistic Regression (connectivity)", "connectivity", LogisticRegression(C=0.1, class_weight="balanced", max_iter=1000, random_state=SEED), 1000),
        ("Logistic Regression (combined)", "combined", LogisticRegression(C=0.1, class_weight="balanced", max_iter=1000, random_state=SEED), 2000),
        ("Linear SVM (metadata)", "metadata", LinearSVC(C=0.1, class_weight="balanced", random_state=SEED), 2000),
        ("Linear SVM (connectivity)", "connectivity", LinearSVC(C=0.1, class_weight="balanced", random_state=SEED), 1000),
        ("Linear SVM (combined)", "combined", LinearSVC(C=0.1, class_weight="balanced", random_state=SEED), 2000),
        ("RBF SVM (combined)", "combined", SVC(C=1.0, kernel="rbf", class_weight="balanced", probability=True, random_state=SEED), 3000),
        ("KNN (metadata)", "metadata", KNeighborsClassifier(n_neighbors=15, weights="distance"), 2000),
        ("Soft probability average (combined)", "combined", VotingClassifier(
            estimators=[("lr", LogisticRegression(C=0.1, class_weight="balanced", max_iter=1000, random_state=SEED)),
                        ("rbf", SVC(C=1.0, kernel="rbf", class_weight="balanced", probability=True, random_state=SEED))],
            voting="soft", weights=[2, 1]), 4000),
    ]
    results, estimators = [], {}
    for name, config, estimator, cost in specs:
        X = as_model_frame(Xdev, conncols, config)
        pred_a = np.zeros(len(Xdev), dtype=int); pred_s = np.zeros(len(Xdev), dtype=int)
        fold_metrics = []
        for fold, (tr, va) in enumerate(folds):
            for target, dest in zip(TARGETS, (pred_a, pred_s)):
                pipe = Pipeline([("prep", make_preprocessor(config, conncols)), ("model", clone(estimator))])
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    pipe.fit(X.iloc[tr], Ydev[target].iloc[tr])
                    dest[va] = pipe.predict(X.iloc[va]).astype(int)
            ya, ys = Ydev.iloc[va][TARGETS[0]].to_numpy(), Ydev.iloc[va][TARGETS[1]].to_numpy()
            fa, fs = weighted_f1_pair(ya, ys, pred_a[va], pred_s[va])
            fold_metrics.append({"fold": fold + 1, "adhd_f1_weighted": fa, "sex_f1_weighted": fs,
                                 "project_score": project_score(ya, ys, pred_a[va], pred_s[va]),
                                 "adhd_accuracy": accuracy_score(ya, pred_a[va]), "sex_accuracy": accuracy_score(ys, pred_s[va])})
        estimators[name] = (config, estimator)
        results.extend({"Model": name, **m} for m in fold_metrics)
        print("CV complete:", name, "mean project score", round(np.mean([m["project_score"] for m in fold_metrics]), 3), flush=True)
    return pd.DataFrame(results), estimators


def summarize(folds_df):
    rows=[]
    metric_cols=[("adhd_f1_weighted","ADHD F1 (weighted)"),("sex_f1_weighted","Sex F1 (weighted)"),
                 ("project_score","Project Score"),("adhd_accuracy","ADHD Accuracy"),("sex_accuracy","Sex Accuracy")]
    for name,g in folds_df.groupby("Model",sort=False):
        row={"Model":name}
        for col,label in metric_cols:
            row[label]=f"{g[col].mean():.3f} ± {g[col].std(ddof=1):.3f}"
        rows.append(row)
    return pd.DataFrame(rows)


def fit_predict_pair(Xtr, Ytr, Xev, config, estimator, conncols):
    pred=[]; probs=[]; pipes=[]
    for target in TARGETS:
        pipe=Pipeline([("prep",make_preprocessor(config)),("model",clone(estimator))])
        pipe.fit(as_model_frame(Xtr,conncols,config),Ytr[target])
        pred.append(pipe.predict(as_model_frame(Xev,conncols,config)).astype(int))
        probs.append(pipe.predict_proba(as_model_frame(Xev,conncols,config))[:,1] if hasattr(pipe[-1],"predict_proba") else None)
        pipes.append(pipe)
    return pred,probs,pipes


def save_figures(summary, hold, preds, ablation):
    FIG.mkdir(parents=True,exist_ok=True)
    cv=pd.read_csv(OUT/"table1_fold_results.csv")
    means=cv.groupby("Model")["project_score"].mean(); sds=cv.groupby("Model")["project_score"].std(ddof=1)
    fig,ax=plt.subplots(figsize=(13,6)); names=list(means.index); colors=["#e67e22" if "FINAL" in n else "#5277a3" for n in names]
    ax.bar(range(len(names)),means.values,yerr=sds.values,capsize=4,color=colors)
    ax.set_xticks(range(len(names)),names,rotation=35,ha="right"); ax.set_ylabel("Project score (weighted F1 mean)"); ax.set_xlabel("Model"); ax.set_title("Shared five-fold cross-validation project score")
    ax.text(.01,-.29,"Caption: Bars show fold means and standard deviation error bars; the final selected estimator is highlighted.",transform=ax.transAxes,fontsize=9)
    fig.tight_layout();fig.savefig(FIG/"figure1_cv_project_score.png",dpi=240,bbox_inches="tight");plt.close(fig)
    fig,axs=plt.subplots(1,2,figsize=(10,4.5))
    for ax,target,pred in zip(axs,TARGETS,preds):
        cm=confusion_matrix(hold[target],pred,labels=[0,1]); ax.imshow(cm,cmap="Blues")
        ax.set(title=f"{target} confusion matrix",xlabel="Predicted class",ylabel="Actual class",xticks=[0,1],yticks=[0,1])
        for (i,j),v in np.ndenumerate(cm): ax.text(j,i,str(v),ha="center",va="center",color="black",fontsize=13)
    fig.suptitle("Final model errors on the untouched holdout")
    fig.text(.5,.01,"Caption: Cell labels are actual subject counts; holdout scored once after selection.",ha="center",fontsize=9)
    fig.tight_layout(rect=[0,.05,1,.93]);fig.savefig(FIG/"figure2_holdout_confusion_matrices.png",dpi=240,bbox_inches="tight");plt.close(fig)
    fig,ax=plt.subplots(figsize=(7.5,4.5)); ax.bar(ablation["configuration"],ablation["project_mean"],yerr=ablation["project_sd"],capsize=5,color=["#5470a8","#d07852","#648b68"])
    ax.set(title="Feature modality ablation",xlabel="Feature configuration",ylabel="Mean CV project score");fig.text(.5,.01,"Caption: Shared folds show the contribution of metadata and connectivity under the selected linear model.",ha="center",fontsize=9)
    fig.tight_layout(rect=[0,.05,1,1]);fig.savefig(FIG/"figure3_modality_ablation.png",dpi=240,bbox_inches="tight");plt.close(fig)


def main():
    OUT.mkdir(exist_ok=True); FIG.mkdir(exist_ok=True)
    print("Loading TRAIN_NEW, protected holdout, and unlabeled TEST features",flush=True)
    dev, hold, test = load_sources()
    conncols=[c for c in dev.columns if c not in [ID,*TARGETS,*CAT,*NUM]]
    if len(conncols)!=19900: raise ValueError(f"Expected 19900 connectivity columns, found {len(conncols)}")
    Xdev=dev.drop(columns=[ID,*TARGETS]);Ydev=dev[TARGETS].astype(int)
    combo=Ydev[TARGETS[0]].astype(str)+"_"+Ydev[TARGETS[1]].astype(str)
    splitter=StratifiedKFold(n_splits=5,shuffle=True,random_state=SEED)
    folds=list(splitter.split(np.zeros(len(dev)),combo))
    fold_df, estimators=candidate_rows(Xdev,Ydev,conncols,folds)
    # Limited C tuning for the best feature configuration/model family, selected
    # by a compact development-only grid and fixed shared folds.
    preliminary=fold_df.groupby("Model").project_score.mean().sort_values(ascending=False)
    best_name=preliminary.index[0]
    config,base=estimators[best_name]
    # Two-target GridSearchCV selects C independently using weighted F1; the
    # final project is still assessed with the paired project metric.
    tuned=[]
    feature_frame=as_model_frame(Xdev,conncols,config).copy()
    # GridSearchCV supplies its validation feature rows to this scorer. A private
    # row index lets the scorer reconstruct the paired true labels and apply the
    # exact project weights without making either target a model feature.
    feature_frame["__row_index_for_metric__"]=np.arange(len(feature_frame))
    for target in TARGETS:
        y=Ydev[target]
        def weighted_target_f1(estimator, Xscore, yscore, target=target):
            row_ids=Xscore["__row_index_for_metric__"].to_numpy(dtype=int)
            truth=Ydev.iloc[row_ids]
            weights=1+((truth[TARGETS[0]].to_numpy()==1)&(truth[TARGETS[1]].to_numpy()==1))
            predictions=estimator.predict(Xscore)
            return f1_score(yscore,predictions,sample_weight=weights,zero_division=0)
        pipe=Pipeline([("prep",make_preprocessor(config,conncols)),("model",clone(base))])
        if isinstance(base,(LogisticRegression,LinearSVC,SVC)):
            search=GridSearchCV(pipe,{"model__C":[0.1,1.0]},scoring=weighted_target_f1,cv=folds[:3],n_jobs=1,refit=True)
            search.fit(feature_frame,y)
            tuned.append(search.best_estimator_)
        elif isinstance(base,VotingClassifier):
            search=GridSearchCV(pipe,{"model__lr__C":[0.1,1.0]},scoring=weighted_target_f1,cv=folds[:3],n_jobs=1,refit=True)
            search.fit(feature_frame,y)
            tuned.append(search.best_estimator_)
        else:
            pipe.fit(as_model_frame(Xdev,conncols,config),y);tuned.append(pipe)
    tuned_name="Tuned " + best_name
    # CV score of the selected tuned form is generated as out-of-fold predictions
    # using the fixed shared folds; no holdout information enters selection.
    pred_a=np.zeros(len(dev),int);pred_s=np.zeros(len(dev),int);fm=[]
    for fold,(tr,va) in enumerate(folds):
        for j,target in enumerate(TARGETS):
            pp=Pipeline([("prep",make_preprocessor(config,conncols)),("model",clone(tuned[j][-1]))])
            pp.fit(as_model_frame(Xdev.iloc[tr],conncols,config),Ydev[target].iloc[tr])
            (pred_a if j==0 else pred_s)[va]=pp.predict(as_model_frame(Xdev.iloc[va],conncols,config)).astype(int)
        ya,ys=Ydev.iloc[va][TARGETS[0]].to_numpy(),Ydev.iloc[va][TARGETS[1]].to_numpy()
        fa,fs=weighted_f1_pair(ya,ys,pred_a[va],pred_s[va])
        fm.append({"fold":fold+1,"adhd_f1_weighted":fa,"sex_f1_weighted":fs,"project_score":project_score(ya,ys,pred_a[va],pred_s[va]),"adhd_accuracy":accuracy_score(ya,pred_a[va]),"sex_accuracy":accuracy_score(ys,pred_s[va])})
    fold_df=pd.concat([fold_df,pd.DataFrame([{"Model":tuned_name,**m} for m in fm])],ignore_index=True)
    # Soft-voting by arithmetic mean of the two target probability models is
    # retained as a candidate only when both target estimators expose probabilities.
    # In this project the tuned final model is used to avoid extra ensemble fit risk.
    final_name=tuned_name+" [FINAL]"
    fold_df["Model"]=fold_df["Model"].replace({tuned_name:final_name})
    fold_df.to_csv(OUT/"table1_fold_results.csv",index=False,float_format="%.8f")
    summary=summarize(fold_df);summary.to_csv(OUT/"table1.csv",index=False)
    ablation=[]
    for cfg in ("metadata","connectivity","combined"):
        nm=f"Logistic Regression ({cfg})";g=fold_df[fold_df.Model==nm]
        ablation.append({"configuration":cfg.title(),"project_mean":g.project_score.mean(),"project_sd":g.project_score.std(ddof=1)})
    pd.DataFrame(ablation).to_csv(OUT/"modality_ablation.csv",index=False)
    # Holdout is touched for the first time only after CV/tuning/model freeze.
    final_est=[clone(tuned[j][-1]) for j in range(2)]
    hp=[]
    for j,target in enumerate(TARGETS):
        pp=Pipeline([("prep",make_preprocessor(config,conncols)),("model",final_est[j])])
        pp.fit(as_model_frame(Xdev,conncols,config),Ydev[target])
        hp.append(pp.predict(as_model_frame(hold.drop(columns=[ID,*TARGETS]),conncols,config)).astype(int))
    ha,hs=hold[TARGETS[0]].to_numpy(),hold[TARGETS[1]].to_numpy()
    f1a,f1s=weighted_f1_pair(ha,hs,*hp)
    hold_scores={"ADHD F1 (weighted)":round(f1a,3),"Sex F1 (weighted)":round(f1s,3),"Project Score":round(project_score(ha,hs,*hp),3),
                 "ADHD Accuracy":round(accuracy_score(ha,hp[0]),3),"Sex Accuracy":round(accuracy_score(hs,hp[1]),3),
                 "Holdout subjects":int(len(hold)),"ADHD confusion matrix":confusion_matrix(ha,hp[0],labels=[0,1]).tolist(),"Sex confusion matrix":confusion_matrix(hs,hp[1],labels=[0,1]).tolist(),"model":final_name}
    (OUT/"table2.json").write_text(json.dumps(hold_scores,indent=2),encoding="utf-8")
    # Train final submission predictors on all TRAIN_NEW labels after official
    # holdout evaluation; TEST labels are not present or accessed.
    train_all=pd.concat([dev,hold],ignore_index=True);Xall=train_all.drop(columns=[ID,*TARGETS]);Yall=train_all[TARGETS].astype(int)
    fitted=[]
    for j,target in enumerate(TARGETS):
        pp=Pipeline([("prep",make_preprocessor(config,conncols)),("model",clone(tuned[j][-1]))])
        pp.fit(as_model_frame(Xall,conncols,config),Yall[target]);fitted.append(pp)
    testX=test.drop(columns=[ID]);sub=pd.DataFrame({ID:test[ID].astype(str)})
    for j,target in enumerate(TARGETS):sub[target]=fitted[j].predict(as_model_frame(testX,conncols,config)).astype(int)
    sample=read_xlsx(DATA/"SAMPLE_SUBMISSION.xlsx")
    if list(sample.columns)!=list(sub.columns): raise ValueError(f"Submission schema mismatch: {list(sample.columns)} != {list(sub.columns)}")
    # Preserve sample workbook row order by participant_id.
    sub=sub.set_index(ID).loc[sample[ID].astype(str)].reset_index()
    sub.to_csv(OUT/"submission.csv",index=False)
    table2=pd.DataFrame([{"Metric":k,"Value":json.dumps(v) if "matrix" in k.lower() else v} for k,v in hold_scores.items() if k!="model"])
    table2.to_csv(OUT/"table2.csv",index=False)
    save_figures(summary,hold,hp,pd.DataFrame(ablation))
    final_cv=fold_df[fold_df.Model==final_name].project_score
    manifest={"seed":SEED,"folds":5,"n_development":len(dev),"n_holdout":len(hold),"n_test":len(test),"final_model":final_name,"final_configuration":config,"selected_parameters":[str(tuned[j][-1].get_params()) for j in range(2)],"cv_final_mean":float(final_cv.mean()),"cv_final_sd":float(final_cv.std(ddof=1)),"holdout":hold_scores,"versions":{}}
    import sklearn,sys
    manifest["versions"]={"python":sys.version.split()[0],"numpy":np.__version__,"pandas":pd.__version__,"scikit-learn":sklearn.__version__}
    (OUT/"model_run.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8")
    print("OFFICIAL HOLDOUT",json.dumps(hold_scores),flush=True)
    print("FINAL",final_name,"CV",fold_df[fold_df.Model==final_name].project_score.mean(),"±",fold_df[fold_df.Model==final_name].project_score.std(ddof=1),flush=True)


if __name__=="__main__": main()
