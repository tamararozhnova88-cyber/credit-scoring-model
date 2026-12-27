"""Versioned candidate preparation. Never overwrite the serving champion."""
import argparse
import hashlib
import json
from pathlib import Path
from datetime import datetime, timezone
import pandas as pd
from sklearn.metrics import roc_auc_score
from src.data.validation import TARGET, validate
from mlops.evaluate import scores
from mlops.train_bundle import build


def retrain(train, validation, champion, registry, epochs):
    train,validation=Path(train),Path(validation)
    for path in (train,validation):
        validate(pd.read_csv(path))
    data_hash=hashlib.sha256(train.read_bytes()+validation.read_bytes()).hexdigest()
    registry=Path(registry); registry.mkdir(parents=True,exist_ok=True)
    version=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")+"-"+data_hash[:10]
    candidate=registry/version
    result=build(str(train),str(validation),str(candidate),epochs,42,.70)
    frame=pd.read_csv(validation)
    old=float(roc_auc_score(frame[TARGET],scores(champion,frame)))
    new=result["models"]["model.int8.onnx"]["auc"]
    record={"version":version,"data_sha256":data_hash,"candidate_auc":new,"champion_auc":old,
            "eligible_for_review":new>=old-.01,"status":"candidate"}
    (candidate/"registry.json").write_text(json.dumps(record,indent=2))
    if not record["eligible_for_review"]:
        raise SystemExit("Candidate regressed; champion unchanged")
    return record


if __name__=="__main__":
    p=argparse.ArgumentParser()
    for arg in ("train","validation","champion","registry"):
        p.add_argument("--"+arg,required=True)
    p.add_argument("--epochs",type=int,default=30)
    a=p.parse_args(); retrain(a.train,a.validation,a.champion,a.registry,a.epochs)
