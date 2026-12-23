output "politica_copias" {
  description = "ID de la política (EC2 > Lifecycle Manager)"
  value       = aws_dlm_lifecycle_policy.diaria.id
}
