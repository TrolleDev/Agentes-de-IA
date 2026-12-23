# Copia diaria del disco del servidor, hecha por AWS (Data Lifecycle Manager).
# Esto NO gestiona el servidor ni su disco: "terraform destroy" no puede borrarlos.

# "data" solo lee. Si el disco no existe en esta región, el plan falla aquí
data "aws_ebs_volume" "servidor" {
  filter {
    name   = "volume-id"
    values = [var.volumen_id]
  }
}

# Pone una etiqueta al disco. La copia busca los discos que la tengan
resource "aws_ec2_tag" "copia_diaria" {
  resource_id = data.aws_ebs_volume.servidor.id
  key         = "CopiaDiaria"
  value       = "si"
}

# Rol: la identidad que usa AWS para hacer las copias. Solo puede asumirlo ese servicio
data "aws_iam_policy_document" "confianza" {
  statement {
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["dlm.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "copias" {
  name               = "agentes-copias-ebs"
  assume_role_policy = data.aws_iam_policy_document.confianza.json
}

# Permisos ya preparados por AWS para este servicio
resource "aws_iam_role_policy_attachment" "copias" {
  role       = aws_iam_role.copias.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSDataLifecycleManagerServiceRole"
}

resource "aws_dlm_lifecycle_policy" "diaria" {
  description        = "Copia diaria del servidor de agentes"
  execution_role_arn = aws_iam_role.copias.arn
  state              = "ENABLED"

  policy_details {
    resource_types = ["VOLUME"]

    target_tags = {
      (aws_ec2_tag.copia_diaria.key) = aws_ec2_tag.copia_diaria.value
    }

    schedule {
      name      = "Diaria"
      copy_tags = true

      create_rule {
        interval      = 24
        interval_unit = "HOURS"
        times         = [var.hora_utc]
      }

      retain_rule {
        count = var.copias_guardadas
      }
    }
  }
}
