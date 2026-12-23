# Se ejecuta con "terraform test". El proveedor es falso: no usa tu cuenta de AWS
mock_provider "aws" {
  mock_data "aws_ebs_volume" {
    defaults = {
      id = "vol-0123456789abcdef0"
    }
  }

  mock_data "aws_iam_policy_document" {
    defaults = {
      json = "{\"Version\":\"2012-10-17\",\"Statement\":[]}"
    }
  }

  mock_resource "aws_iam_role" {
    defaults = {
      arn = "arn:aws:iam::123456789012:role/prueba"
    }
  }
}

variables {
  volumen_id = "vol-0123456789abcdef0"
}

run "copia_el_disco_indicado" {
  assert {
    condition     = aws_ec2_tag.copia_diaria.resource_id == var.volumen_id
    error_message = "La etiqueta tiene que ir en el disco del servidor."
  }

  assert {
    condition     = aws_dlm_lifecycle_policy.diaria.policy_details[0].target_tags == tomap({ CopiaDiaria = "si" })
    error_message = "La política tiene que buscar la misma etiqueta que lleva el disco."
  }

  assert {
    condition     = aws_dlm_lifecycle_policy.diaria.policy_details[0].schedule[0].retain_rule[0].count == 7
    error_message = "Por defecto se guardan 7 copias."
  }
}

run "rechaza_un_id_que_no_es_de_un_disco" {
  command = plan

  variables {
    volumen_id = "i-0123456789abcdef0"
  }

  expect_failures = [var.volumen_id]
}
