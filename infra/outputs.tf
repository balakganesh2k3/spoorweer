output "resource_group_name" {
  value = azurerm_resource_group.main.name
}

output "data_lake_storage_account_name" {
  value = azurerm_storage_account.data_lake.name
}
