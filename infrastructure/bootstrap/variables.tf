variable "project_id" {
  description = "Google Cloud project ID"
  type        = string
}

variable "region" {
  description = "Default deployment region"
  type        = string
  default     = "europe-west3"
}