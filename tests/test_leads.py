import pytest
from conftest import LEAD
from sqlalchemy import func, update

from app import tareas
from app.modelos import Mensaje


def ver(cliente, lead_id):
    return cliente.get(f"/api/leads/{lead_id}").json()


def test_un_lead_interesante_recorre_la_oficina(cliente, lead, trabajar):
    trabajar()
    detalle = ver(cliente, lead)

    assert detalle["email"] == "marta@clinica.example"
    assert detalle["categoria"] == "caliente"
    assert detalle["estado"] == "sincronizado"
    assert detalle["crm_id"] == "CRM-0001"
    assert [(t["agente"], t["estado"], t["progreso"]) for t in detalle["tareas"]] == [
        ("analista", "terminada", 100),
        ("redactor", "terminada", 100),
        ("archivera", "terminada", 100),
    ]
    assert [m["tipo"] for m in detalle["mensajes"]] == ["respuesta"]
    assert detalle["mensajes"][0]["enviado"] is None


def test_un_lead_frio_se_archiva_sin_respuesta(cliente, trabajar):
    datos = LEAD | {"mensaje": "Oferta exclusiva de SEO"}
    lead_id = cliente.post("/api/leads", json=datos).json()["id"]
    trabajar()
    detalle = ver(cliente, lead_id)

    assert detalle["categoria"] == "frio"
    assert detalle["mensajes"] == []
    assert detalle["crm_id"]


def test_el_correo_no_se_repite(cliente, lead):
    respuesta = cliente.post("/api/leads", json=LEAD | {"email": "MARTA@clinica.example"})

    assert respuesta.status_code == 409


@pytest.mark.parametrize(
    "cambio",
    [
        {"nombre": "  "},
        {"nombre": "a\nb"},
        {"email": "sin-arroba"},
        {"mensaje": ""},
        {"mensaje": "x" * 5001},
        {"mensaje": "nulo\x00"},
    ],
)
def test_datos_no_validos(cliente, cambio):
    assert cliente.post("/api/leads", json=LEAD | cambio).status_code == 422


def test_el_panel_cuenta_lo_que_pasa(cliente, lead, trabajar):
    antes = cliente.get("/api/panel").json()
    assert antes["total_en_cola"] == 1
    assert antes["tareas"][0]["estado"] == "en_cola"

    trabajar()
    despues = cliente.get("/api/panel").json()

    assert len(despues["agentes"]) == 4
    assert despues["total_en_cola"] == 0
    assert despues["total_calientes"] == 1
    assert [p["nombre"] for p in despues["pendientes"]] == ["Marta Rubio"]


def test_paginas_de_leads(cliente):
    ids = [cliente.post("/api/leads/ejemplo").json()["id"] for _ in range(3)]

    primera = cliente.get("/api/leads?limite=2").json()
    segunda = cliente.get(f"/api/leads?limite=2&antes_de={primera[-1]['id']}").json()

    assert [x["id"] for x in primera + segunda] == ids[::-1]


def test_seguimiento_solo_despues_de_enviar(cliente, lead, trabajar):
    trabajar()
    pedir = f"/api/leads/{lead}/seguimiento"
    assert cliente.post(pedir).status_code == 409

    mensaje = ver(cliente, lead)["mensajes"][0]["id"]
    assert cliente.post(f"/api/mensajes/{mensaje}/enviado").status_code == 204
    assert cliente.post(pedir).status_code == 202
    trabajar()

    detalle = ver(cliente, lead)
    assert detalle["estado"] == "en_seguimiento"
    assert [m["tipo"] for m in detalle["mensajes"]] == ["respuesta", "seguimiento"]


def test_seguimiento_automatico_cuando_pasan_los_dias(cliente, lead, trabajar, sesion):
    trabajar()
    assert tareas.buscar_seguimientos() == []

    def enviar_hace_dias(dias):
        hace = func.now() - func.make_interval(0, 0, 0, dias)
        sesion.execute(update(Mensaje).values(enviado=hace))
        sesion.commit()

    enviar_hace_dias(2)
    assert tareas.buscar_seguimientos() == []

    enviar_hace_dias(4)
    nuevas = tareas.buscar_seguimientos()
    assert len(nuevas) == 1
    assert tareas.buscar_seguimientos() == []

    tareas.ejecutar(nuevas[0])
    # El borrador nuevo espera a la persona: no se encarga otro encima.
    assert tareas.buscar_seguimientos() == []

    enviar_hace_dias(4)
    tareas.ejecutar(tareas.buscar_seguimientos()[0])
    enviar_hace_dias(4)
    # Dos seguimientos como mucho.
    assert tareas.buscar_seguimientos() == []


def test_un_lead_cerrado_sale_de_pendientes(cliente, lead, trabajar):
    assert cliente.post(f"/api/leads/{lead}/cerrar").status_code == 409
    trabajar()
    assert cliente.post(f"/api/leads/{lead}/cerrar").status_code == 204

    assert cliente.get("/api/panel").json()["pendientes"] == []
    assert cliente.post(f"/api/leads/{lead}/seguimiento").status_code == 409
