###############################################################################
# Infrastructure as Code - SAP BTP subaccount + Cloud Foundry environment
# -----------------------------------------------------------------------------
# Uses the official SAP BTP Terraform provider to provision, in a repeatable
# and version-controlled way, the subaccount and Cloud Foundry environment that
# host the S.Origin data quality dashboard.
#
# This file is illustrative IaC for the DT502 proof of concept. Apply with:
#   terraform init
#   terraform plan
#   terraform apply
###############################################################################

terraform {
  required_providers {
    btp = {
      source  = "SAP/btp"
      version = "~> 1.0"
    }
  }
}

# Global account connection (credentials supplied via environment variables,
# never hard-coded - see BTP Credential Store for runtime secrets).
provider "btp" {
  globalaccount = var.globalaccount_subdomain
}

variable "globalaccount_subdomain" {
  type        = string
  description = "Subdomain of the SAP BTP global account."
}

variable "region" {
  type        = string
  default     = "eu10"
  description = "BTP region hosting the subaccount."
}

variable "admin_email" {
  type        = string
  description = "Administrator email for the subaccount."
}

# --- Subaccount -------------------------------------------------------------
resource "btp_subaccount" "innovation_labs" {
  name      = "innovation-labs-dq"
  subdomain = "innovation-labs-dq"
  region    = var.region
}

# --- Entitlement: Cloud Foundry runtime ------------------------------------
resource "btp_subaccount_entitlement" "cf_runtime" {
  subaccount_id = btp_subaccount.innovation_labs.id
  service_name  = "APPLICATION_RUNTIME"
  plan_name     = "MEMORY"
  amount        = 2
}

# --- Cloud Foundry environment instance ------------------------------------
resource "btp_subaccount_environment_instance" "cf" {
  subaccount_id    = btp_subaccount.innovation_labs.id
  name             = "sorigin-dq-cf"
  environment_type = "cloudfoundry"
  service_name     = "cloudfoundry"
  plan_name        = "standard"
  parameters = jsonencode({
    instance_name = "sorigin-dq-cf"
  })
}

# --- Admin role collection assignment --------------------------------------
resource "btp_subaccount_role_collection_assignment" "admin" {
  subaccount_id        = btp_subaccount.innovation_labs.id
  role_collection_name = "Subaccount Administrator"
  user_name            = var.admin_email
}

output "subaccount_id" {
  value       = btp_subaccount.innovation_labs.id
  description = "ID of the provisioned subaccount."
}

output "cf_environment" {
  value       = btp_subaccount_environment_instance.cf.name
  description = "Name of the Cloud Foundry environment instance."
}
