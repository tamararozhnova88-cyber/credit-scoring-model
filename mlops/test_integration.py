import os
from pathlib import Path
import pytest


def test_ab_deterministic():
    pytest.importorskip("onnxruntime")
    from mlops.serve import variant_for
    assert variant_for("same",0)=="A"
    assert variant_for("same",100)=="B"
    assert variant_for("same",50)==variant_for("same",50)
    b=sum(variant_for(str(i),20)=="B" for i in range(1000))
    assert 150<b<250


def test_http_model(monkeypatch):
    pytest.importorskip("onnxruntime")
    if not Path("models/neural/model.int8.onnx").exists():
        pytest.skip("Run train_bundle first")
    from fastapi.testclient import TestClient
    from mlops.serve import app
    monkeypatch.setenv("AB_PERCENT","100")
    monkeypatch.setenv("SCORING_API_TOKEN","test-only")
    d={"LIMIT_BAL":100000,"SEX":1,"EDUCATION":2,"MARRIAGE":1,"AGE":35}
    d.update({f"PAY_{i}":0 for i in [0,2,3,4,5,6]})
    d.update({f"BILL_AMT{i}":1000 for i in range(1,7)})
    d.update({f"PAY_AMT{i}":100 for i in range(1,7)})
    with TestClient(app) as c:
        assert c.get("/ready").status_code==200
        assert c.post("/predict",json=d).status_code==401
        r=c.post("/predict",json=d,headers={"Authorization":"Bearer test-only"})
        assert r.status_code==200
        assert 0<=r.json()["default_probability"]<=1
        assert r.json()["variant"]=="B"
        assert "scoring_predictions_total" in c.get("/metrics").text
