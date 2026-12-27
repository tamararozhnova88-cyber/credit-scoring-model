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


## Проверка
GitHub Actions CI run 52106445631: staging и production успешно выполнили
`terraform init -backend=false` и `terraform validate` для коммита
`75af067e7266174bb58437c6a456184a6e452722`. Это не проверка cloud plan или apply.
В модуль VPC добавлен NAT gateway и маршрут egress. Укажите допустимый
`admin_cidr` для доступа к приватному master и проверьте маршрутизацию из runner.
Параметры можно скопировать из terraform.tfvars.example.
