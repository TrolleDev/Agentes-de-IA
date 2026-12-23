terraform {
  required_version = ">= 1.15"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.75"
    }
  }
}

provider "aws" {
  region = var.region

  # Marca todo lo que cree Terraform, para distinguirlo de lo hecho a mano
  default_tags {
    tags = {
      Proyecto   = "agentes-de-ia"
      Gestionado = "terraform"
    }
  }
}
