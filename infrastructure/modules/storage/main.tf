variable "bucket" { type = string }
resource "yandex_storage_bucket" "artifacts" {
  bucket = var.bucket
  anonymous_access_flags {
    read = false
    list = false
    config_read = false
  }
  versioning {
    enabled = true
  }
  force_destroy = false
}
output "bucket" { value = yandex_storage_bucket.artifacts.bucket }
