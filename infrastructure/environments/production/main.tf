terraform {
  required_version = ">= 1.6.3"
  required_providers {
    yandex = {
      source = "yandex-cloud/yandex"
      version = "~> 0.130"
    }
  }
  backend "s3" {
    key = "production/terraform.tfstate"
    region = "ru-central1"
    endpoints = { s3 = "https://storage.yandexcloud.net" }
    skip_credentials_validation = true
    skip_region_validation = true
    skip_requesting_account_id = true
    skip_metadata_api_check = true
    skip_s3_checksum = true
  }
}
variable "admin_cidr" { type = string }
variable "cloud_id" { type = string }
variable "folder_id" { type = string }
variable "zone" { type = string }
variable "bucket" { type = string }
variable "cluster_sa_id" { type = string }
variable "node_sa_id" { type = string }
variable "kms_key_id" { type = string }
variable "enable_gpu" {
  type = bool
  default = false
}
provider "yandex" {
  cloud_id = var.cloud_id
  folder_id = var.folder_id
  zone = var.zone
}
module "network" {
  source = "../../modules/network"
  name = "credit-production"
  zone = var.zone
  admin_cidr = var.admin_cidr
  cidr = "10.30.0.0/24"
}
module "storage" {
  source = "../../modules/storage"
  bucket = var.bucket
}
module "kubernetes" {
  source = "../../modules/kubernetes"
  name = "credit-production"
  zone = var.zone
  network_id = module.network.network_id
  subnet_id = module.network.subnet_id
  security_group_id = module.network.security_group_id
  cluster_sa_id = var.cluster_sa_id
  node_sa_id = var.node_sa_id
  kms_key_id = var.kms_key_id
  enable_gpu = var.enable_gpu
}
module "monitoring" {
  source = "../../modules/monitoring"
  name = "credit-production"
  folder_id = var.folder_id
}
output "cluster_id" { value = module.kubernetes.cluster_id }

