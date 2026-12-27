"""Batch drift monitor using Evidently and delayed labels; no live PII logging."""
import argparse
import json
import time
from pathlib import Path
import pandas as pd
from evidently.report import Report
from evidently.metric_preset import DataDriftPreset
from sklearn.metrics import roc_auc_score, brier_score_loss
from src.data.validation import TARGET
from mlops.evaluate import scores


def analyze(reference, current, model_dir, output):
    ref = pd.read_csv(reference)
    cur = pd.read_csv(current)
    if min(len(ref),len(cur)) < 100:
        raise ValueError("At least 100 rows per window")
    features = list(ref.drop(columns=[TARGET,"ID"],errors="ignore").columns)
    r = ref[features].copy()
    c = cur[features].copy()
    r["score"] = scores(model_dir,ref)
    c["score"] = scores(model_dir,cur)
    report = Report(metrics=[DataDriftPreset(drift_share=.3)])
    report.run(reference_data=r,current_data=c)
    dest = Path(output); dest.mkdir(parents=True,exist_ok=True)
    report.save_html(str(dest/"evidently.html"))
    result = report.as_dict()
    drift = next(m["result"] for m in result["metrics"] if "dataset_drift" in m["result"])
    summary = {"timestamp":time.time(),"reference_rows":len(ref),"current_rows":len(cur),
               "share_drifted":float(drift["share_of_drifted_columns"]),
               "data_drift":bool(drift["dataset_drift"]),
               "concept_drift_proxy":None,"performance_decay":None}
    # Use reference labeled validation cohort, not training data, for comparison.
    if TARGET in ref and TARGET in cur and ref[TARGET].nunique()==2 and cur[TARGET].nunique()==2:
        ref_auc = float(roc_auc_score(ref[TARGET],r["score"]))
        cur_auc = float(roc_auc_score(cur[TARGET],c["score"]))
        rb = float(brier_score_loss(ref[TARGET],r["score"]))
        cb = float(brier_score_loss(cur[TARGET],c["score"]))
        summary.update(reference_auc=ref_auc,current_auc=cur_auc,reference_brier=rb,current_brier=cb,
                       performance_decay=bool(ref_auc-cur_auc>.05),
                       concept_drift_proxy=bool(cb-rb>.03))
    summary["warning"]=any(summary[k] is True for k in ("data_drift","performance_decay","concept_drift_proxy"))
    tmp = dest/"summary.tmp"; tmp.write_text(json.dumps(summary,indent=2)); tmp.replace(dest/"summary.json")
    print(json.dumps(summary,indent=2))
    return summary


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--reference",required=True); p.add_argument("--current",required=True)
    p.add_argument("--model-dir",default="models/neural"); p.add_argument("--output",default="reports/drift")
    a=p.parse_args(); analyze(a.reference,a.current,a.model_dir,a.output)
