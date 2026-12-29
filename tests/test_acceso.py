import os

import pytest

from app.main import app


def rutas_de_la_api() -> list[tuple[str, str]]:
    rutas = []
    for ruta, metodos in app.openapi()["paths"].items():
        if ruta.startswith("/api/") and ruta != "/api/sesion":
            for metodo in metodos:
                rutas.append((metodo, ruta.replace("{", "").replace("}", "")))
    return rutas


@pytest.mark.parametrize(("metodo", "ruta"), rutas_de_la_api())
def test_sin_clave_no_se_entra(anonimo, metodo, ruta):
    ruta = ruta.replace("lead_id", "1").replace("mensaje_id", "1").replace("tarea_id", "1")

    assert anonimo.request(metodo, ruta).status_code == 401


def test_clave_incorrecta(anonimo):
    assert anonimo.post("/api/sesion", json={"clave": "otra ñ"}).status_code == 401
    assert anonimo.get("/api/panel", headers={"X-API-Key": "otra"}).status_code == 401
    assert anonimo.get("/api/panel", cookies={"sesion_agentes": "x"}).status_code == 401


def test_entrar_y_salir_del_panel(anonimo):
    respuesta = anonimo.post("/api/sesion", json={"clave": os.environ["CLAVE_API"]})
    galleta = respuesta.headers["set-cookie"]

    assert "HttpOnly" in galleta
    assert "samesite=strict" in galleta.lower()
    assert os.environ["CLAVE_API"] not in galleta
    assert anonimo.get("/api/panel").status_code == 200

    anonimo.delete("/api/sesion")
    assert anonimo.get("/api/panel").status_code == 401
