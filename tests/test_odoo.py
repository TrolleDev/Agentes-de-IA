import json

import httpx2 as httpx
import pytest

from app import tareas
from app.crm.odoo import CRMOdoo, estrellas
from app.errores import ErrorDefinitivo, ErrorTemporal
from app.ia.base import DatosLead

LEAD = DatosLead(
    1, "Marta", "marta@clinica.example", "Clínica", "Hola <script>\nadiós", 82, "Pide precio", "Sí"
)


def odoo_que_responde(respuestas, visto=None):
    def responder(peticion):
        modelo, metodo = peticion.url.path.split("/")[-2:]
        if modelo == "res.users":
            return httpx.Response(200, json=[2])
        if visto is not None:
            visto[metodo] = json.loads(peticion.content)
        return httpx.Response(200, json=respuestas[metodo])

    return CRMOdoo(httpx.MockTransport(responder))


def test_crea_el_lead_y_escapa_el_mensaje():
    visto = {}
    crm = odoo_que_responde({"search": [], "create": [7]}, visto)

    assert crm.guardar_contacto(LEAD) == "ODOO-7"
    ficha = visto["create"]["vals_list"][0]
    assert ficha["email_from"] == LEAD.email
    assert ficha["priority"] == "2"
    assert ficha["user_id"] == 2
    assert "&lt;script&gt;<br>adiós" in ficha["description"]


def test_si_ya_existe_no_lo_duplica_ni_lo_cambia():
    visto = {}

    assert odoo_que_responde({"search": [3]}, visto).guardar_contacto(LEAD) == "ODOO-3"
    assert list(visto) == ["search"]


@pytest.mark.parametrize(
    ("fichas", "abierto"),
    [
        ([{"active": True, "won_status": "pending"}], True),
        ([{"active": True, "won_status": "won"}], False),
        ([{"active": False, "won_status": "lost"}], False),
        ([], False),
    ],
)
def test_sabe_si_sigue_abierto(fichas, abierto):
    assert odoo_que_responde({"search_read": fichas}).sigue_abierto("ODOO-3") is abierto


def test_enlace_solo_para_las_fichas_de_odoo():
    crm = odoo_que_responde({})

    assert crm.enlace("ODOO-3").endswith("/odoo/crm/3")
    assert crm.enlace("CRM-0001") is None


@pytest.mark.parametrize(
    ("estado", "error"), [(503, ErrorTemporal), (401, ErrorDefinitivo), (403, ErrorDefinitivo)]
)
def test_errores_de_odoo(estado, error):
    crm = CRMOdoo(httpx.MockTransport(lambda _: httpx.Response(estado, json={})))

    with pytest.raises(error):
        crm.guardar_contacto(LEAD)


def test_estrellas():
    assert [estrellas(n) for n in (None, 39, 40, 70, 90)] == ["0", "0", "1", "2", "3"]


def test_no_se_insiste_a_quien_ya_esta_cerrado_en_el_crm(cliente, lead, trabajar, monkeypatch):
    trabajar()
    mensaje = cliente.get(f"/api/leads/{lead}").json()["mensajes"][0]["id"]
    cliente.post(f"/api/mensajes/{mensaje}/enviado")
    monkeypatch.setattr("app.crm.simulado.CRMSimulado.sigue_abierto", lambda *_: False)

    cliente.post(f"/api/leads/{lead}/seguimiento")
    trabajar()

    detalle = cliente.get(f"/api/leads/{lead}").json()
    assert detalle["estado"] == "cerrado"
    assert len(detalle["mensajes"]) == 1
    assert tareas.buscar_seguimientos() == []
