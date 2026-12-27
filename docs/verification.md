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
| GitHub Actions pytest | PASS | 15 passed; 1 warning |
| Neural train, ONNX, INT8, benchmark | PASS | both synthetic models trained and exported |
| Evidently report | PASS | synthetic batch |
| Integration tests | PASS | 2 passed; 1 warning |
| Real UCI training, CPU/GPU, Docker/K8s/Cloud | Not verified | need data, runtime and/or infrastructure |
 
CI details: https://github.com/tamararozhnova88-cyber/credit-scoring-model/actions/runs/52106445631
All jobs in the linked CI run completed successfully. A subsequent run for commit
7e8b41731c2ce81ae9c48d186c90bb44d0a3ca2c also passed both Terraform jobs; its expanded
Python/Docker smoke job was still running. See latest CI for final state. No paid instances provisioned.

## Latest verified run: 52107189848
Commit 83b184107b40ff4192f144fa30bd463c2fdca086: all three jobs success. 15 pytest and 2 integration tests, independent synthetic holdout agreement, ONNX/INT8, Evidently, both Terraform validate, both Docker images built, running backend returned HTTP 200 readiness. 90/90 successful HTTP requests. Previous readiness connection-reset failure resolved by retrying all transient errors. The UCI data access step initially targeted CSV rather than its DVC pointer; fixed in subsequent commit, actual data experiment still pending at this point.
