resource "google_artifact_registry_repository" "autoscale" {
  location      = var.region
  repository_id = "autoscale"
  description   = "Autoscale container images"
  format        = "DOCKER"

  depends_on = [
    google_project_service.services
  ]
}