# Runbook — учебный сервис
| Сигнал | Порог | Первичные действия |
|---|---|---|
| ScoringDown | 1 мин | Проверить pods, readiness, наличие model.int8.onnx, события Kubernetes |
| ScoringHighErrorRate | 5% за 5 мин | Графики, безопасные JSON-логи, статус зависимостей; rollback |
| ScoringSlow | p95 > 250 мс | CPU throttling, HPA, размер батча, сравнить последнюю версию |
| ModelDrift | флаг data/performance drift | Проверить источник данных, дождаться меток, сравнить кандидата |
| DriftReportMissing/Stale | 5 мин / 24 ч | Проверить Airflow, файлы и отчёт, перезапустить мониторинг |
| ScoringErrorsInLogs | >10 ошибок/5 мин | Проверить версии, correlate с latency и status |
 
## Порядок реагирования
1. Зафиксировать время, окружение, SHA образа, сигнал; не копировать персональные данные.
2. Проверить `kubectl -n scoring-production get pods,hpa`, `kubectl -n scoring-production describe deploy backend`.
3. Проверить `kubectl -n scoring-production logs -l app=backend --tail=100` и Grafana.
4. При регрессии остановить продвижение, вернуть последний проверенный SHA:
   `kubectl -n scoring-production rollout undo deploy/backend`.
   При изменении frontend — также его Deployment. Проверить rollout и smoke.
5. Если дрифт, не переобучать на данных без подтверждённых меток; проверять quality gate и версию,
   результаты A/B и fairness до ручного одобрения. Сохранить отчёт инцидента.
6. Подключить реальный канал оповещений Alertmanager с секретом из внешнего secret store.
   Локально алерты видны в интерфейсе, уведомления наружу не настроены.
