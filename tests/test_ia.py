import json

import httpx2 as httpx
import pytest

from app.agentes.analista import categoria_de
from app.agentes.base import revisar_borrador
from app.config import ajustes
from app.errores import ErrorDefinitivo, ErrorTemporal
from app.ia.base import Borrador, DatosLead, RespuestaIAInvalida
from app.ia.gemini import IAGemini

LEAD = DatosLead(1, "Marta", "marta@clinica.example", "Clínica", "Quiero presupuesto")


def gemini_que_responde(texto=None, estado=200, visto=None):
    def responder(peticion):
        if visto is not None:
            visto.append(peticion)
        contenido = {"candidates": [{"content": {"parts": [{"text": texto}]}}]}
        return httpx.Response(estado, json=contenido)

    return IAGemini(httpx.MockTransport(responder))


def test_gemini_cualifica_sin_recibir_el_correo():
    visto = []
    texto = json.dumps({"puntuacion": 82, "resumen": "Pide presupuesto", "motivo": "Compra clara"})
    resultado = gemini_que_responde(texto, visto=visto).cualificar(LEAD)

    assert resultado.puntuacion == 82
    assert LEAD.email not in visto[0].content.decode()


@pytest.mark.parametrize("texto", ["no es json", '{"puntuacion": 900}', "{}"])
def test_una_respuesta_rara_no_se_acepta(texto):
    with pytest.raises(RespuestaIAInvalida):
        gemini_que_responde(texto).cualificar(LEAD)


def test_una_respuesta_vacia_no_se_acepta():
    ia = IAGemini(httpx.MockTransport(lambda _: httpx.Response(200, json={"candidates": []})))

    with pytest.raises(RespuestaIAInvalida):
        ia.cualificar(LEAD)


@pytest.mark.parametrize(
    ("estado", "error"),
    [(429, ErrorTemporal), (503, ErrorTemporal), (400, ErrorDefinitivo), (403, ErrorDefinitivo)],
)
def test_errores_de_gemini(estado, error):
    with pytest.raises(error):
        gemini_que_responde("", estado=estado).cualificar(LEAD)


def test_si_el_modelo_esta_saturado_responde_el_de_reserva():
    visto = []

    def responder(peticion):
        visto.append(peticion.url.path)
        if ajustes().gemini_modelo in peticion.url.path:
            return httpx.Response(503)
        texto = json.dumps({"puntuacion": 50, "resumen": "Pregunta", "motivo": "Sin prisa"})
        contenido = {"candidates": [{"content": {"parts": [{"text": texto}]}}]}
        return httpx.Response(200, json=contenido)

    assert IAGemini(httpx.MockTransport(responder)).cualificar(LEAD).puntuacion == 50
    assert ajustes().gemini_modelo_reserva in visto[1]


def test_sin_conexion_se_reintenta():
    def cortar(peticion):
        raise httpx.ConnectError("sin red")

    with pytest.raises(ErrorTemporal):
        IAGemini(httpx.MockTransport(cortar)).cualificar(LEAD)


@pytest.mark.parametrize("cuerpo", ["Entra en https://malo.example", "Escribe a otro@malo.example"])
def test_un_borrador_con_enlaces_se_descarta(cuerpo):
    with pytest.raises(RespuestaIAInvalida):
        revisar_borrador(Borrador(asunto="Hola", cuerpo=cuerpo))


def test_categorias():
    assert [categoria_de(n) for n in (0, 39, 40, 69, 70, 100)] == [
        "frio",
        "frio",
        "templado",
        "templado",
        "caliente",
        "caliente",
    ]


def test_gemini_sin_clave_no_arranca():
    with pytest.raises(ValueError, match="GEMINI_API_KEY"):
        type(ajustes())(ia_proveedor="gemini", gemini_api_key="")
