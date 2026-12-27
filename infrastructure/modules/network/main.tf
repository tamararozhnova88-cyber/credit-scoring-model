variable "name" { type = string }
variable "zone" { type = string }
variable "cidr" { type = string }
resource "yandex_vpc_network" "main" {
  name = var.name
}
resource "yandex_vpc_subnet" "main" {
  name = var.name
  zone = var.zone
  network_id = yandex_vpc_network.main.id
  v4_cidr_blocks = [var.cidr]
}
resource "yandex_vpc_security_group" "cluster" {
  name = "${var.name}-cluster"
  network_id = yandex_vpc_network.main.id
  ingress {
    protocol = "ANY"
    predefined_target = "self_security_group"
  }
  egress {
    protocol = "ANY"
    v4_cidr_blocks = ["0.0.0.0/0"]
  }
  ingress {
    protocol = "TCP"
    port = 443
    predefined_target = "loadbalancer_healthchecks"
  }
}
output "network_id" { value = yandex_vpc_network.main.id }
output "subnet_id" { value = yandex_vpc_subnet.main.id }
output "security_group_id" { value = yandex_vpc_security_group.cluster.id }
