# Итоговый проект: промышленное развертывание скоринговой системы

## Исходная основа

Репозиторий содержит sklearn-модель, FastAPI, DVC, MLflow и первичный мониторинг PSI.
Новая нейросеть разрабатывается **параллельно** текущей модели без нарушения прежнего пайплайна.
В рамках учебного проекта не следует использовать выводы модели для реальных кредитных решений.

## Этап 1 — обучение нейросети и экспорт ONNX

Установка зависимостей (Python 3.11):

```powershell
python -m pip install -r requirements-neural.txt
dvc pull
python -m src.models.neural --epochs 30
python -m scripts.model_training.onnx_conversion
python -m scripts.model_training.quantize_onnx
python -m scripts.benchmarks.inference
pytest -q
```

Файлы модели создаются в `models/neural/`. Метрики валидации сохраняются в
`models/neural/training_metrics.json` и `models/neural/onnx_validation.json`.
Результаты измерения задержек — в `reports/benchmarks/cpu.json`.
Команды GPU benchmark и cloud-тестирование требуют соответствующего оборудования;
результаты нельзя подменять оценочными значениями.

## Управление качеством

Для валидации используем отдельный split **внутри training**, поэтому исходный
holdout не участвует в подборе эпох. Параметры препроцессинга обучаются только
на training-части; применяются одинаково при инференсе.
Здесь намеренно не заменяется существующая production API без интеграционных проверок.

## Предстоящие этапы

- Terraform VPC, storage, managed Kubernetes, удалённое состояние.
- Security Groups, node groups, Kubernetes deployments, secrets, ingress и HPA.
- CD staging/production и security scanning.
- Prometheus/Grafana/Loki и алерты с runbook.
- Evidently drift, concept drift, version management.
- Airflow DAG и проверка качества перед promotion.
