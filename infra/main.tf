# Deliberately minimal for now — only what's needed to prove the bronze
# layer can land in Azure instead of the local filesystem. Compute
# (Functions/Data Factory for scheduling) gets added once the ingestion
# scripts are stable locally — no point provisioning a scheduler for code
# that's still changing daily.

resource "azurerm_resource_group" "main" {
  name     = "${var.project_name}-${var.environment}-rg"
  location = var.location
}

# ADLS Gen2 storage account — hierarchical namespace enabled, since that's
# what makes the bronze/silver/gold partition layout behave like real
# directories instead of flat blob-name prefixes.
resource "azurerm_storage_account" "data_lake" {
  name                            = "${var.project_name}${var.environment}dl" # must be globally unique, no dashes
  resource_group_name             = azurerm_resource_group.main.name
  location                        = azurerm_resource_group.main.location
  account_tier                    = "Standard"
  account_replication_type        = "LRS" # locally redundant is enough for a portfolio project; GRS if this were real prod
  is_hns_enabled                  = true  # enables ADLS Gen2 hierarchical namespace
  allow_nested_items_to_be_public = false
}

resource "azurerm_storage_data_lake_gen2_filesystem" "bronze" {
  name               = "bronze"
  storage_account_id = azurerm_storage_account.data_lake.id
}

resource "azurerm_storage_data_lake_gen2_filesystem" "silver" {
  name               = "silver"
  storage_account_id = azurerm_storage_account.data_lake.id
}

resource "azurerm_storage_data_lake_gen2_filesystem" "gold" {
  name               = "gold"
  storage_account_id = azurerm_storage_account.data_lake.id
}

# Deliberately NOT yet included, added when we get to that layer:
# - Data Factory or Function App for scheduled ingestion
# - Key Vault for API keys (currently local .env — fine for local dev,
#   NOT fine for anything scheduled in the cloud)
# - Azure SQL / Synapse / Fabric for dbt to run against instead of local DuckDB
