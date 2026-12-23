variable "region" {
  description = "Región de AWS donde está el servidor"
  type        = string
  default     = "eu-north-1"
}

variable "volumen_id" {
  description = "ID del disco del servidor (EC2 > Volúmenes)"
  type        = string

  validation {
    condition     = can(regex("^vol-[0-9a-f]{8,17}$", var.volumen_id))
    error_message = "Tiene que ser un ID de volumen, por ejemplo vol-0123456789abcdef0."
  }
}

variable "hora_utc" {
  description = "Hora de la copia diaria, en UTC"
  type        = string
  default     = "05:00"
}

variable "copias_guardadas" {
  description = "Cuántas copias se guardan. Al llegar al límite se borra la más antigua"
  type        = number
  default     = 7

  validation {
    condition     = var.copias_guardadas >= 1 && var.copias_guardadas <= 30
    error_message = "Entre 1 y 30, para no acumular gasto."
  }
}
