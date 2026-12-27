"""Independent labeled evaluation and artifact quality gate."""
import argparse
import json
from pathlib import Path
import joblib
import numpy as np
import onnxruntime as ort
import pandas as pd
from sklearn.metrics import roc_auc_score, brier_score_loss, f1_score
from src.data.validation import TARGET


def scores(directory, frame, filename="model.int8.onnx"):
    directory = Path(directory)
    pre = joblib.load(directory/"preprocessor.joblib")
    x = pre["preprocessor"].transform(pre["features"].transform(frame.drop(columns=[TARGET], errors="ignore")))
    opts = ort.SessionOptions(); opts.intra_op_num_threads = 1; opts.inter_op_num_threads = 1
    session = ort.InferenceSession(str(directory/filename), opts, providers=["CPUExecutionProvider"])
    logits = session.run(None, {"features":np.asarray(x,dtype="float32")})[0]
    return 1/(1+np.exp(-np.clip(logits,-80,80)))


def evaluate(directory, test_csv, min_auc=.70, max_drop=.01):
    frame = pd.read_csv(test_csv)
    y = frame[TARGET]
    results = {}
    for name in ["model.onnx","model.int8.onnx"]:
        p = scores(directory,frame,name)
        results[name] = {"auc":float(roc_auc_score(y,p)), "brier":float(brier_score_loss(y,p)),
                         "f1":float(f1_score(y,p>=.5,zero_division=0)),
                         "bytes":(Path(directory)/name).stat().st_size}
    a,b = results.values()
    passed = b["auc"]>=min_auc and a["auc"]-b["auc"]<=max_drop
    result = {"test_rows":len(frame),"test_csv":str(test_csv),"models":results,"passed":bool(passed)}
    (Path(directory)/"evaluation.json").write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
    if not passed:
        raise SystemExit("Quality gate failed")
    return result


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--model-dir",default="models/neural")
    p.add_argument("--test",default="data/processed/test.csv")
    p.add_argument("--min-auc",type=float,default=.70)
    args=p.parse_args()
    evaluate(args.model_dir,args.test,args.min_auc)
