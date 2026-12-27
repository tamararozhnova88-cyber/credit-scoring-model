# Архитектура
```mermaid
flowchart TD
  U[Учебная заявка] --> I[Ingress TLS]
  I --> F[Frontend]
  F --> B[FastAPI ONNX / A-B]
  B --> A[Champion INT8]
  B --> C[Challenger INT8]
  B --> P[Prometheus]
  B --> L[Loki via Alloy]
  P --> G[Grafana / Alertmanager]
  L --> G
  D[DVC / Object Storage] --> T[PyTorch training]
  T --> O[ONNX export / INT8 / holdout gate]
  O --> CI[GitHub Actions / scan / registry]
  CI --> S[Staging / smoke test]
  S --> R[Production / rolling update]
  R --> B
  M[Delayed labels / batch data] --> E[Evidently]
  E --> W[Airflow DAG]
  W --> T
  E --> P
```
Private Kubernetes master, NAT for egress, two node minimum, HPA for backend.
Terraform state bucket separate from versioned artifact bucket. GPU pool opt-in.
Staging and production have independent VPC/state. The current master is zonal,
not a verified regional HA deployment. No cloud apply is part of this submission.
 
A/B: deterministic hash of experiment ID, default B share 0% in production,
10% staging; both models are trained separately (seeds 42/43). Metrics are
aggregated by variant. A/B does not imply statistical superiority: need linked
delayed outcomes, sufficient sample size and pre-specified quality/fairness criteria.
A model score is not a calibrated decision; no automated credit approvals.
