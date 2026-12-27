# Verification — 27 декабря 2026
 
| Check | Result | Scope |
|---|---|---|
| Python compileall | PASS | src, scripts, mlops, airflow, k8s available source files |
| YAML/JSON parsing | PASS | manifests and dashboard syntax, not API/schema conformance |
| bash -n | PASS | deployment script |
| Synthetic generator | PASS | 960 train / 240 test records, 23 features, no missing values |
| Kubernetes renderer | PASS | image rendering / hostname / A-B percentage |
| Drift exporter | PASS | missing and present report response |
| Terraform init/validate staging | PASS | GitHub Actions run 52106445631, commit 75af067 |
| Terraform init/validate production | PASS | same CI run |
| Full pytest local | Not run | pytest and PyTorch/ONNX/Pandera absent locally |
| Real UCI training, CPU/GPU, Docker/K8s/Cloud | Not verified | need data, runtime and/or infrastructure |
 
CI details: https://github.com/tamararozhnova88-cyber/credit-scoring-model/actions/runs/52106445631
The GitHub Actions Python job was still in progress at the time of this report.
Latest CI jobs show the final validation state. No paid instances provisioned.
