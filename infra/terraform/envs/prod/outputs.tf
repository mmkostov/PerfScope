output "app_server_ip" {
  value = module.app_vps.ipv4_address
}

output "data_server_ip" {
  value = module.data_vps.ipv4_address
}

output "monitoring_server_ip" {
  value = module.monitoring_vps.ipv4_address
}
