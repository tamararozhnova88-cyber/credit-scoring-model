variable "name" { type = string }
variable "zone" { type = string }
variable "network_id" { type = string }
variable "subnet_id" { type = string }
variable "security_group_id" { type = string }
variable "cluster_sa_id" { type = string }
variable "node_sa_id" { type = string }
variable "kms_key_id" { type = string }
variable "enable_gpu" {
  type = bool
  default = false
}
resource "yandex_kubernetes_cluster" "main" {
  name = var.name
  network_id = var.network_id
  service_account_id = var.cluster_sa_id
  node_service_account_id = var.node_sa_id
  master {
    public_ip = false
    security_group_ids = [var.security_group_id]
    zonal {
      zone = var.zone
      subnet_id = var.subnet_id
    }
  }
  kms_provider {
    key_id = var.kms_key_id
  }
  network_policy_provider = "CALICO"
}
resource "yandex_kubernetes_node_group" "cpu" {
  cluster_id = yandex_kubernetes_cluster.main.id
  name = "${var.name}-cpu"
  instance_template {
    platform_id = "standard-v3"
    resources {
      cores = 4
      memory = 8
    }
    boot_disk {
      type = "network-ssd"
      size = 64
    }
    network_interface {
      subnet_ids = [var.subnet_id]
      security_group_ids = [var.security_group_id]
      nat = false
    }
  }
  scale_policy {
    auto_scale {
      min = 2
      max = 6
      initial = 2
    }
  }
  allocation_policy {
    location {
      zone = var.zone
    }
  }
}
resource "yandex_kubernetes_node_group" "gpu" {
  count = var.enable_gpu ? 1 : 0
  cluster_id = yandex_kubernetes_cluster.main.id
  name = "${var.name}-gpu"
  instance_template {
    platform_id = "gpu-standard-v3"
    resources {
      cores = 8
      memory = 48
      gpus = 1
    }
    boot_disk {
      type = "network-ssd"
      size = 100
    }
    network_interface {
      subnet_ids = [var.subnet_id]
      security_group_ids = [var.security_group_id]
      nat = false
    }
  }
  scale_policy {
    fixed_scale {
      size = 1
    }
  }
  allocation_policy {
    location {
      zone = var.zone
    }
  }
}
output "cluster_id" { value = yandex_kubernetes_cluster.main.id }
