terraform {
  required_version = ">= 1.7.0"

  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 3.90"
    }
  }

  # Once real, this should point at an Azure Storage Account backend (not
  # local state) so state isn't lost or diverges across machines. Left as
  # local for now since no Storage Account exists yet to host it — chicken
  # and egg, resolved once the first `apply` creates one.
  # backend "azurerm" {
  #   resource_group_name  = "tfstate-rg"
  #   storage_account_name = "<globally-unique-name>"
  #   container_name       = "tfstate"
  #   key                  = "ns-weather-pipeline.tfstate"
  # }
}

provider "azurerm" {
  features {}
}
