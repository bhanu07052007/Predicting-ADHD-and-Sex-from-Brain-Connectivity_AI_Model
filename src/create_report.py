"""Build the course report from the generated result tables and figures."""
from pathlib import Path
import csv, json
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import letter, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
                                Image, PageBreak, KeepTogether)

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"CS24B1032_report.pdf"
RESULTS=ROOT/"outputs"
styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name="ReportTitle",parent=styles["Title"],fontName="Helvetica-Bold",fontSize=18,leading=21,textColor=colors.HexColor("#17324D"),alignment=TA_CENTER,spaceAfter=4))
styles.add(ParagraphStyle(name="SubTitle",parent=styles["Normal"],fontSize=10.5,leading=13,alignment=TA_CENTER,textColor=colors.HexColor("#4D6070"),spaceAfter=10))
styles.add(ParagraphStyle(name="H1x",parent=styles["Heading1"],fontSize=14,leading=17,textColor=colors.HexColor("#17324D"),spaceBefore=7,spaceAfter=4))
styles.add(ParagraphStyle(name="Bodyx",parent=styles["BodyText"],fontSize=11,leading=14,spaceAfter=5))
styles.add(ParagraphStyle(name="Smallx",parent=styles["BodyText"],fontSize=8,leading=10,spaceAfter=2))
styles.add(ParagraphStyle(name="Captionx",parent=styles["BodyText"],fontSize=8.5,leading=10.5,italic=True,textColor=colors.HexColor("#465767"),spaceAfter=5))

def p(txt,style="Bodyx"): return Paragraph(txt,styles[style])
def read_table():
    with (RESULTS/"table1.csv").open(encoding="utf-8-sig",newline="") as f:return list(csv.reader(f))
def figure(path,width,height):
    img=Image(str(RESULTS/"figures"/path),width=width,height=height,kind="proportional")
    return img
def footer(canvas,doc):
    canvas.saveState();w,h=landscape(letter)
    canvas.setStrokeColor(colors.HexColor("#D6DDE2"));canvas.line(34,29,w-34,29)
    canvas.setFont("Helvetica",8);canvas.setFillColor(colors.HexColor("#5A6B78"))
    canvas.drawString(36,17,"PRML Final Project | CS24B1032")
    canvas.drawRightString(w-36,17,f"Page {doc.page}")
    canvas.restoreState()

def main():
    model=json.loads((RESULTS/"model_run.json").read_text(encoding="utf-8"))
    hold=model["holdout"]
    with (RESULTS/"table1.csv").open(encoding="utf-8-sig",newline="") as f:
        rows=list(csv.DictReader(f))
    final_row=next(r for r in rows if "[FINAL]" in r["Model"])
    cv_mean,cv_sd=[float(x.strip()) for x in final_row["Project Score"].split("±")]
    doc=SimpleDocTemplate(str(OUT),pagesize=landscape(letter),rightMargin=36,leftMargin=36,topMargin=30,bottomMargin=38,title="Predicting ADHD and Sex from Brain Connectivity")
    story=[]
    story += [p("Predicting ADHD and Sex from Brain Connectivity","ReportTitle"),p("A. Bhanu Venkata Naga Sai | Roll Number CS24B1032 | PRML Final Project","SubTitle")]
    story += [p("1. Summary","H1x"),p("This project predicts ADHD_Outcome and Sex_F from functional connectivity and metadata in the course-provided WiDS Datathon data. The final traditional machine-learning approach uses separate, class-weighted logistic classifiers with fold-fitted preprocessing and supervised feature selection. Development comparisons used shared stratified folds and the project’s weighted mean F1 metric. The selected combined-feature model achieved a development cross-validation project score of <b>{:.3f} +/- {:.3f}</b>. On the protected holdout, it achieved a project score of <b>{:.3f}</b>, with weighted F1 of <b>{:.3f}</b> for ADHD and <b>{:.3f}</b> for sex. The competition submission contains predictions for all test IDs in sample order; test labels were not read.".format(cv_mean,cv_sd,hold["Project Score"],hold["ADHD F1 (weighted)"],hold["Sex F1 (weighted)"]))]
    story += [p("2. Data","H1x"),p("TRAIN_NEW contains 1,213 labeled children, 19,900 Pearson connectivity features, 18 quantitative metadata fields and 9 coded categorical fields. Targets are ADHD_Outcome (0/1) and Sex_F (0/1). The target counts are 831/382 for ADHD classes 1/0 and 416/797 for sex classes 1/0. Metadata include missing values, especially MRI scan age and second-parent fields; the Phase 2 report records 912 missing metadata cells among development subjects. Input and label sources were joined by participant_id with one-to-one validation. The identifier remains in side data only. The TEST files provide unlabeled predictors. Site and enrollment-year distributions differ between training and test, which limits how well random within-training validation may represent competition performance." )]
    story += [PageBreak(),p("3. Validation design","H1x"),p("Before feature development, the existing Phase 2 script reserved 243 of 1,213 TRAIN_NEW children (20.03% after integer rounding) as a holdout, stratified on the four joint ADHD/sex label combinations using seed 42. It saved holdout and development IDs. The complementary 970 children formed development data. The holdout was excluded from feature choices, candidate comparisons, and hyperparameter tuning. Shared five-fold stratified cross-validation on joint target codes was used for every model row. Once the final model and hyperparameters were chosen from development results, the model was fit on development data and scored on the holdout. The final model's reported CV uses the same shared folds after C was selected using the first three development folds. It is therefore a selection-affected estimate, not a nested-CV estimate. The held-out score is an estimate for unseen children; the site/year shift and small sample size are important limits." )]
    story += [p("4. Methods","H1x"),p("The comparison included a most-frequent DummyClassifier, logistic regression and linear SVM across metadata-only, connectivity-only and combined inputs, plus an RBF SVM and metadata KNN. A soft probability-average ensemble was also evaluated. Metadata numeric fields used median imputation with missingness indicators and standardization; coded categories used most-frequent imputation and one-hot encoding. Connectivity features used fold-fitted variance filtering, standardization and SelectKBest(f_classif), retaining 300 features per target. Every learned transform remained inside a sklearn Pipeline/ColumnTransformer. Class weights handled target imbalance. Hyperparameters were tuned on development folds with GridSearchCV and a weighted-F1 scorer using paired true labels. No thresholds were selected. Random forests and boosting were not pursued because the sample is small relative to the 19,900-dimensional connectivity block and the selected regularized linear family was competitive at materially lower cost." )]
    story += [PageBreak(),p("5. Results: shared-fold comparison","H1x"),p("Table 1 reports mean +/- sample standard deviation across the same development folds. Each metric is rounded to three decimals. The combined logistic model and the soft probability average both scored 0.694 on average; the simpler tuned logistic model was selected. Metadata-only logistic regression scored 0.681, while connectivity-only logistic regression scored 0.637. This supports a contribution from combining modalities in this validation design, while target-proximal questionnaire metadata remains a possible proxy source.","Bodyx")]
    raw=read_table()
    headers=raw[0]
    data=[[p(v.replace(" ± "," +/- "),"Smallx") for v in row] for row in raw]
    table=Table(data,colWidths=[190,103,103,103,103,103],repeatRows=1,hAlign="LEFT")
    table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#17324D")),("TEXTCOLOR",(0,0),(-1,0),colors.white),
        ("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),("FONTSIZE",(0,0),(-1,-1),7.1),("LEADING",(0,0),(-1,-1),8),
        ("GRID",(0,0),(-1,-1),0.35,colors.HexColor("#B9C4CC")),("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#F2F5F7")]),
        ("BACKGROUND",(0,-1),(-1,-1),colors.HexColor("#E6EEF3")),("VALIGN",(0,0),(-1,-1),"MIDDLE"),
        ("ALIGN",(1,1),(-1,-1),"CENTER"),("LEFTPADDING",(0,0),(-1,-1),4),("RIGHTPADDING",(0,0),(-1,-1),4),
        ("TOPPADDING",(0,0),(-1,-1),2),("BOTTOMPADDING",(0,0),(-1,-1),2)]))
    story += [table,Spacer(1,5),figure("figure1_cv_project_score.png",7.25*inch,2.05*inch),p("Figure 1. Shared-fold project scores with standard-deviation error bars. The final tuned model is identified in the chart.","Captionx"),PageBreak()]
    story += [p("5. Results: held-out evaluation and ablation","H1x"),p("Table 2 records the single official evaluation of the selected model on the protected holdout. Confusion matrices use rows for actual class (0, 1) and columns for predicted class (0, 1). Accuracy is reported separately from the weighted F1 project metric.")]
    tab2=[["Held-out metric","Value"],["Holdout subjects",str(model["n_holdout"])],["ADHD F1 (weighted)",f"{hold['ADHD F1 (weighted)']:.3f}"],["Sex F1 (weighted)",f"{hold['Sex F1 (weighted)']:.3f}"],["Project score",f"{hold['Project Score']:.3f}"],["ADHD accuracy",f"{hold['ADHD Accuracy']:.3f}"],["Sex accuracy",f"{hold['Sex Accuracy']:.3f}"],["ADHD confusion matrix",str(hold["ADHD confusion matrix"])],["Sex confusion matrix",str(hold["Sex confusion matrix"])]]
    t2=Table(tab2,colWidths=[2.25*inch,4.0*inch],hAlign="LEFT")
    t2.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#17324D")),("TEXTCOLOR",(0,0),(-1,0),colors.white),("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),("GRID",(0,0),(-1,-1),0.4,colors.HexColor("#B9C4CC")),("FONTSIZE",(0,0),(-1,-1),9),("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#F2F5F7")]),("VALIGN",(0,0),(-1,-1),"MIDDLE"),("LEFTPADDING",(0,0),(-1,-1),5),("RIGHTPADDING",(0,0),(-1,-1),5),("TOPPADDING",(0,0),(-1,-1),3),("BOTTOMPADDING",(0,0),(-1,-1),3)]))
    story += [t2,Spacer(1,3),figure("figure2_holdout_confusion_matrices.png",5.4*inch,1.5*inch),p("Figure 2. Final-model confusion matrices on the untouched holdout; labels show observed counts.","Captionx"),figure("figure3_modality_ablation.png",4.8*inch,1.05*inch),p("Figure 3. Logistic-regression modality comparison on the shared folds. Combined inputs had the highest mean among these three configurations.","Captionx"),PageBreak()]
    story += [p("6. Discussion","H1x"),p("The combined inputs performed better than connectivity alone in development cross-validation, but the available data do not establish a biological explanation. Questionnaire scales, including SDQ measures, may proxy diagnostic decisions. Administrative site/year features may also encode collection patterns. The holdout score is useful evidence from children excluded from model development, but it remains a random within-training split and does not directly measure generalization across the observed site/year shift. Sex_F performance is lower than ADHD performance on this holdout, which warrants subgroup and calibration checks before any clinical interpretation. The final-model CV estimate is selection-affected because hyperparameter selection and final CV reporting overlap; nested CV would better quantify the selected model's development performance." )]
    story += [p("7. Improvements","H1x"),p("Next steps should prioritize a training-only site/year-aware robustness split, an ablation excluding target-proximal SDQ measures, calibration and threshold analysis from development out-of-fold predictions, and external validation only if the course rules permit it. Larger, more representative labeled cohorts would be needed before using the model in practice. These analyses were not used to modify the reported holdout result." )]
    runlog=RESULTS/"run_log.txt"
    logtext=runlog.read_text(encoding="utf-8") if runlog.exists() else "Reproducibility runs not yet completed."
    story += [p("8. Reproducibility statement","H1x"),p("The project uses seed 42. The pinned environment records Python 3.13.5, NumPy 2.3.5, pandas 2.3.3, and scikit-learn 1.9.1; requirements.txt pins the project libraries. Run the notebook from the repository root with Jupyter, or run the Phase 2 and modeling scripts in sequence. The actual independent-run record is:")]
    story += [p(logtext.replace("&","&amp;").replace("<","&lt;"),"Smallx"),PageBreak()]
    story += [p("9. References and declaration","H1x"),p("WiDS Datathon 2025. Kaggle competition dataset, Predicting ADHD and Sex from Brain Connectivity. https://www.kaggle.com/competitions/widsdatathon2025. The local project bundle supplied the competition files; the original download date was not recorded.","Bodyx"),p("Scikit-learn developers. Scikit-learn documentation for Pipeline, ColumnTransformer, GridSearchCV, metrics, and model-selection APIs. https://scikit-learn.org/stable/.","Bodyx"),p("Declaration: OpenAI Codex was used to assist with code implementation, documentation drafting, formatting, and quality checks. The reported scores and tables were generated by the submitted pipeline from the provided dataset. The student should review the materials, understand the methods, and be prepared to explain them in the viva.","Bodyx")]
    doc.build(story,onFirstPage=footer,onLaterPages=footer)
    print(OUT)

if __name__=="__main__":main()
