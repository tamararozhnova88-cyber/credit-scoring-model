"""Expose aggregate drift state without exposing individual records."""
import json
import os
from pathlib import Path
from fastapi import FastAPI
from starlette.responses import Response

app = FastAPI()


@app.get("/metrics")
def metrics():
    path=Path(os.getenv("DRIFT_REPORT","reports/drift/summary.json"))
    if not path.exists():
        return Response("scoring_drift_report_available 0\n",media_type="text/plain")
    data=json.loads(path.read_text())
    lines=["scoring_drift_report_available 1",
           f"scoring_drift_warning {int(data['warning'])}",
           f"scoring_drift_timestamp_seconds {float(data['timestamp'])}"]
    if data.get("current_auc") is not None:
        lines.append(f"scoring_current_auc {float(data['current_auc'])}")
    return Response("\n".join(lines)+"\n",media_type="text/plain")
