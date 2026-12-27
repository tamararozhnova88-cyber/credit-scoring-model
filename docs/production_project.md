# Итоговый проект MLOps — Рожнова Тамара

Учебное расширение credit-scoring-model, не используется для реальных кредитных решений.
Старая модель, API, DVC pipeline сохранены. Новая система использует `mlops.serve:app`,
reuse существующего препроцессинга, ONNX Runtime INT8 и две версии MLP.

## 1. Локальный запуск (PowerShell, Python 3.11)
Из корня репозитория:
```powershell
git fetch origin
git switch feature/mlops-production-project
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt -r mlops/requirements-training.txt pyyaml
dvc pull data/raw/UCI_Credit_Card.csv.dvc
python -m src.data.make_dataset data/raw/UCI_Credit_Card.csv data/processed
python -m mlops.train_bundle
python -m scripts.benchmarks.inference
python -m pytest -q
```
Для автономного smoke (не реальные метрики): 
```powershell
python -m mlops.demo_data
python -m mlops.train_bundle --train data/demo/train.csv --test data/demo/test.csv --epochs 5 --min-auc 0.55
python -m pytest -q mlops/test_integration.py
```
Артефакты: model.pt, model.onnx, model.int8.onnx, preprocessor.joblib и JSON метрик
в models/neural и models/challenger. DVC: `dvc repro neural` (не заменяет baseline).
Не загружать синтетический артефакт в production.
 
## 2. Docker и наблюдаемость
```powershell
$env:GRAFANA_PASSWORD = "choose-a-local-password"
docker compose -f docker-compose.mlops.yml up --build -d
python -m mlops.load_test --instance local-cpu
python -m mlops.drift --reference data/processed/train.csv --current data/processed/test.csv
```
Локальные адреса: frontend :8080, API :8000/docs, Grafana :3000, Prometheus :9090,
Alertmanager :9093, Loki :3100. Для drift используйте отдельную labeled validation reference
в реальном сценарии: пример train/test только для демонстрации интерфейса.
Grafana dashboard и Loki log alert настроены; Alloy с docker.sock предназначен
только для доверенной локальной среды (read-only mount не ограничивает API сокета).
Для production — отдельный агент логов с минимальными правами.
 
## 3. Cloud / Kubernetes
См. [Terraform](../infrastructure/README.md). Не выполнять apply в рамках проверки без оплаты.
После создания своего кластера, с доступного из VPC хоста: установить ingress-nginx,
metrics-server, создать namespaces scoring-staging, scoring-production, monitoring.
Создать TLS secret scoring-tls с действительным сертификатом, registry pull credentials
если образы закрыты, и scoring-secret через отдельный безопасный процесс.
Для мониторинга:
```bash
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm upgrade --install monitoring prometheus-community/kube-prometheus-stack -n monitoring --create-namespace -f monitoring/kubernetes/prometheus-values.yml
kubectl apply -f monitoring/kubernetes/servicemonitor.yaml
kubectl apply -f monitoring/kubernetes/rules.yaml
kubectl -n monitoring create configmap scoring-dashboard --from-file=monitoring/grafana/dashboards/scoring.json --dry-run=client -o yaml | kubectl apply -f -
kubectl -n monitoring label configmap scoring-dashboard grafana_dashboard=1 --overwrite
```
Для production Loki/Alloy и drift exporter требуют отдельного установки/хранилища и
конфигурации namespace; compose демонстрирует их связку локально.
 
## 4. CI/CD
CI автоматически запускает синтетический smoke, тесты и Terraform validate без backend.
Workflow Build test deploy monitor запускается вручную; build/training uses real DVC dataset,
security gate pip-audit and Trivy; push images by commit SHA. deploy=true разрешает
staging → production → monitor, только после настройки GitHub Environments (обязательное
approval production), self-hosted runner scoring-private с kubectl, Python, PyYAML,
requests, доступом в приватный VPC. Environment secrets KUBE_CONFIG_B64, SCORING_API_TOKEN,
SCORING_HOST (variable), DagsHub credentials if necessary. No keys in Git.
Rolling update verifies readiness and HTTPS smoke; script attempts rollback to previous image
on failure. First failed deployment is removed. No Istio blue-green/shadow.
 
## 5. Drift and retraining
```bash
python -m mlops.drift --reference data/incoming/reference.csv --current data/incoming/current.csv
python -m mlops.retrain --train data/incoming/train.csv --validation data/incoming/validation.csv --champion models/neural --registry models/registry
```
Reference/current are independent comparable windows. Concept drift proxy is change
in Brier, AUC decay requires delayed binary labels. Without labels status is unknown,
not zero. Evidently report HTML + summary JSON feed drift exporter.
Airflow 2.10 DAG in airflow/dags, deploy into existing Airflow with project mounted
at SCORING_PROJECT_DIR and requirements installed; incoming files must be validated and
training and validation cohorts must be disjoint by customer/time. A successful candidate
gets version and data hash, compared to champion; promotion is intentionally human-reviewed
via new immutable image release, no overwrite. A/B hash uses opaque ID, no PII logs.
 
## 6. Evidence and criteria
| Rubric | Implementation | Remaining verification |
|---|---|---|
| 5 Model | train_bundle, ONNX validation, INT8, benchmark | actual CPU/GPU and UCI run |
| 7 Cloud | Terraform 4 modules, remote state, NAT, SG, CPU/GPU groups | provider validate, plan, quotas, zonal master limitation |
| 8 Containers/K8s | Dockerfile stages, DVC stage, separate services, probes, HPA, TLS, config/secret | Docker and cluster launch |
| 5 CI/CD | workflows, scanning, staging/production, rollback | runners, GHCR, env credentials |
| 8 Monitoring | Prometheus, Grafana, Loki, Alloy, metrics/log alerts, runbook | live demonstration and notification channel |
| 7 Drift | Evidently, delayed labels, versioned A/B | actual labeled windows and outcome experiment |
| 5 Automation | Airflow schedule/data/drift gate, registry, HPA | Airflow deployment, operational test |
| 5 Docs | architecture, benchmark protocol, this guide, runbook | attach actual reports |
 
See [architecture](architecture.md), [benchmark report](benchmark_report.md), [runbook](runbook.md).
No paid resources created or merge to main; actual production-grade credit service requires
independent fairness, calibration, privacy/security and regulatory validation.

### Локальный Airflow
Дополнительный `docker-compose.airflow.yml` запускает PostgreSQL, scheduler и webserver.
Задайте локально AIRFLOW_DB_PASSWORD (URL-safe), AIRFLOW_FERNET_KEY (Fernet),
AIRFLOW_WEB_SECRET и AIRFLOW_ADMIN_PASSWORD; не сохраняйте их в Git.
Подготовьте `data/incoming/{reference,current,train,validation}.csv` и проверьте
право записи в models/registry и reports/drift у AIRFLOW_UID (Linux: id -u).
Запуск: `docker compose -f docker-compose.airflow.yml up --build -d`, UI :8081.
Проверьте DAG credit_retraining, входные партии и состояние candidate registry.
Compose не проверялся в текущем окружении, где Docker недоступен.
