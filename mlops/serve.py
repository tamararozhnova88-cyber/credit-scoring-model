"""Educational scoring service. No credit approval decisions or personal data logs."""
import hashlib
import hmac
import json
import logging
import os
import time
from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np
import onnxruntime as ort
import pandas as pd
from fastapi import FastAPI, HTTPException, Request
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from starlette.responses import Response
from src.api.app import ClientData

app = FastAPI(title="Credit scoring research API", version="2.0")
REQUESTS = Counter("scoring_requests_total", "HTTP requests", ["route", "status"])
LATENCY = Histogram("scoring_request_duration_seconds", "HTTP latency", ["route"])
PREDICTIONS = Counter("scoring_predictions_total", "Scores", ["variant"])
SCORES = Histogram("scoring_probability", "Score distribution", ["variant"],
                   buckets=(.1,.2,.3,.4,.5,.6,.7,.8,.9,1.0))
logging.basicConfig(level=logging.INFO, format="%(message)s")
log = logging.getLogger("scoring")


def variant_for(identifier, percent):
    if not 0 <= percent <= 100:
        raise ValueError("Invalid A/B percentage")
    return "B" if int(hashlib.sha256(identifier.encode()).hexdigest()[:8], 16) % 100 < percent else "A"


@lru_cache(maxsize=2)
def load_variant(variant):
    directory = Path(os.environ.get("MODEL_DIR", "models/neural"))
    if variant == "B":
        directory = Path(os.environ.get("CHALLENGER_DIR", "models/challenger"))
    # Only load trusted, immutable artifacts created by the training pipeline.
    prep = joblib.load(directory / "preprocessor.joblib")
    options = ort.SessionOptions()
    options.intra_op_num_threads = int(os.getenv("ORT_THREADS", "1"))
    options.inter_op_num_threads = 1
    session = ort.InferenceSession(str(directory / "model.int8.onnx"), options,
                                   providers=["CPUExecutionProvider"])
    version = hashlib.sha256((directory / "model.int8.onnx").read_bytes()).hexdigest()[:12]
    return prep, session, version


@app.middleware("http")
async def observe(request: Request, call_next):
    start = time.perf_counter()
    status = 500
    route = request.url.path if request.url.path in ("/predict","/ready","/health","/metrics","/") else "other"
    try:
        response = await call_next(request)
        status = response.status_code
        return response
    finally:
        elapsed = time.perf_counter() - start
        if route != "/metrics":
            REQUESTS.labels(route, str(status)).inc()
            LATENCY.labels(route).observe(elapsed)
            log.info(json.dumps({"event":"http_request","route":route,"status":status,
                                 "duration_ms":round(elapsed*1000,3)}))


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/ready")
def ready():
    try:
        load_variant("A")
        if int(os.environ.get("AB_PERCENT", "0")):
            load_variant("B")
    except Exception as exc:
        raise HTTPException(503, "Model unavailable") from exc
    return {"status": "ready"}


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.post("/predict")
def predict(client: ClientData, request: Request):
    token = os.environ.get("SCORING_API_TOKEN")
    if token and not hmac.compare_digest(request.headers.get("Authorization", ""), "Bearer "+token):
        raise HTTPException(401, "Unauthorized")
    # Caller provides opaque experiment ID; no customer identifier is stored.
    variant = variant_for(request.headers.get("X-Experiment-ID", "anonymous"),
                          int(os.getenv("AB_PERCENT", "0")))
    try:
        prep, session, version = load_variant(variant)
        x = prep["preprocessor"].transform(prep["features"].transform(
            pd.DataFrame([client.model_dump()])))
        logits = session.run(None, {"features": np.asarray(x, dtype=np.float32)})[0]
        score = float(1/(1+np.exp(-np.clip(logits[0], -80, 80))))
        if not np.isfinite(score):
            raise ValueError("nonfinite prediction")
    except Exception as exc:
        raise HTTPException(503, "Inference unavailable") from exc
    PREDICTIONS.labels(variant).inc()
    SCORES.labels(variant).observe(score)
    return {"default_probability":score, "default_prediction":int(score>=.5),
            "variant":variant,"model_version":version,"educational_only":True}
