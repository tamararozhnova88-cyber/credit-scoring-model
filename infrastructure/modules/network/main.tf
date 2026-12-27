variable "name" { type = string }
variable "zone" { type = string }
variable "cidr" { type = string }
resource "yandex_vpc_network" "main" {
  name = var.name
}
resource "yandex_vpc_gateway" "nat" {
  name = "${var.name}-nat"
  shared_egress_gateway {}
}
resource "yandex_vpc_route_table" "egress" {
  network_id = yandex_vpc_network.main.id
  static_route {
    destination_prefix = "0.0.0.0/0"
    gateway_id = yandex_vpc_gateway.nat.id
  }
}
resource "yandex_vpc_subnet" "main" {
  name = var.name
  zone = var.zone
  network_id = yandex_vpc_network.main.id
  v4_cidr_blocks = [var.cidr]
  route_table_id = yandex_vpc_route_table.egress.id
}
resource "yandex_vpc_security_group" "cluster" {
  name = "${var.name}-cluster"
  network_id = yandex_vpc_network.main.id
  ingress {
    protocol = "ANY"
    predefined_target = "self_security_group"
  }
  ingress {
    protocol = "TCP"
    port = 443
    v4_cidr_blocks = [var.admin_cidr]
  }
  egress {
    protocol = "ANY"
    v4_cidr_blocks = ["0.0.0.0/0"]
  }
  ingress {
    protocol = "TCP"
    from_port = 0
    to_port = 65535
    predefined_target = "loadbalancer_healthchecks"
  }
}
output "network_id" { value = yandex_vpc_network.main.id }
output "subnet_id" { value = yandex_vpc_subnet.main.id }
output "security_group_id" { value = yandex_vpc_security_group.cluster.id }


variable "admin_cidr" { type = string }
