variable "project_name" {
  description = "Short name used as a prefix for all resource names."
  type        = string
  default     = "nswx"
}

variable "environment" {
  description = "Deployment environment name (dev/prod)."
  type        = string
  default     = "dev"
}

variable "location" {
  # West Europe isn't available in this subscription — Leiden's Azure for
  # Education sandbox restricts deployments to a fixed regional allowlist
  # (confirmed via `az policy assignment list`): norwayeast, swedencentral,
  # switzerlandnorth, austriaeast, italynorth. Sweden Central chosen as the
  # most established of the allowed regions with the broadest Azure
  # service catalog, in case Data Factory/Synapse get added later.
  description = "Azure region, constrained by the education sandbox's allowed-locations policy."
  type        = string
  default     = "swedencentral"
}