"""Airflow 2.10: daily drift and data-change trigger, candidate quality gate."""
import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
import os
from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.operators.python import ShortCircuitOperator, PythonOperator

ROOT = os.environ.get("SCORING_PROJECT_DIR","/opt/credit-scoring")
DATA = Path(os.environ.get("SCORING_BATCH_DIR",f"{ROOT}/data/incoming"))
REGISTRY = Path(os.environ.get("SCORING_REGISTRY",f"{ROOT}/models/registry"))
DRIFT = Path(ROOT)/"reports/drift/summary.json"


def trigger():
    files=[DATA/"train.csv",DATA/"validation.csv"]
    digest=hashlib.sha256(b"".join(p.read_bytes() for p in files)).hexdigest()
    state=REGISTRY/"last_success.json"
    previous=json.loads(state.read_text()) if state.exists() else {}
    warning=json.loads(DRIFT.read_text())["warning"]
    return digest!=previous.get("digest") or (warning and not previous.get("warning",False))


def record_success():
    files=[DATA/"train.csv",DATA/"validation.csv"]
    digest=hashlib.sha256(b"".join(p.read_bytes() for p in files)).hexdigest()
    REGISTRY.mkdir(parents=True,exist_ok=True)
    (REGISTRY/"last_success.json").write_text(json.dumps(
        {"digest":digest,"warning":json.loads(DRIFT.read_text())["warning"]}))


with DAG("credit_retraining",start_date=datetime(2025,1,1,tzinfo=timezone.utc),
         schedule="@daily",catchup=False,max_active_runs=1,
         default_args={"retries":1,"retry_delay":timedelta(minutes=5)}) as dag:
    monitor=BashOperator(task_id="monitor",cwd=ROOT,
        bash_command='python -m mlops.drift --reference "$REF" --current "$CURRENT" ',
        env={"REF":str(DATA/"reference.csv"),"CURRENT":str(DATA/"current.csv")},append_env=True)
    should_train=ShortCircuitOperator(task_id="data_or_drift_trigger",python_callable=trigger)
    train=BashOperator(task_id="train_validate_register",cwd=ROOT,
        bash_command='python -m mlops.retrain --train "$TRAIN" --validation "$VAL" --champion "$CHAMPION" --registry "$REGISTRY"',
        env={"TRAIN":str(DATA/"train.csv"),"VAL":str(DATA/"validation.csv"),
             "CHAMPION":f"{ROOT}/models/neural","REGISTRY":str(REGISTRY)},append_env=True)
    finish=PythonOperator(task_id="record_success",python_callable=record_success)
    monitor >> should_train >> train >> finish
