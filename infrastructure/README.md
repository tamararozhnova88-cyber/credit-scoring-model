# Terraform — Yandex Cloud

Учебная конфигурация. Перед apply необходимо проверить доступность платформ GPU, квоты,
IAM-роли, сетевой доступ к приватному master и исходящий доступ узлов к registry
(через управляемый NAT или приватные endpoints). GPU выключен по умолчанию.
Зональный master не является полноценной multi-zone HA конфигурацией.

Создайте отдельный приватный versioned bucket для Terraform state заранее.
Не храните ключи в Git. Используйте переменные окружения AWS_ACCESS_KEY_ID,
AWS_SECRET_ACCESS_KEY и YC_TOKEN. Service accounts и KMS key передаются как
входные параметры и должны быть созданы администратором с минимальными правами.

В каждом окружении:
```powershell
terraform init -backend-config="bucket=YOUR_STATE_BUCKET"
terraform fmt -recursive
terraform validate
terraform plan -out=tfplan
```

Не запускайте apply без проверки стоимости и плана. Фактический validate/plan
в облачной среде пока не выполнен.
