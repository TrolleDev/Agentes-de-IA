def test_salud_responde_ok(anonimo):
    respuesta = anonimo.get("/salud")

    assert respuesta.status_code == 200
    assert respuesta.json() == {"estado": "ok"}


def test_salud_completa_mira_la_base_de_datos(anonimo):
    assert anonimo.get("/salud/completa").status_code == 200


def test_el_panel_se_sirve_con_cabeceras_de_seguridad(anonimo):
    respuesta = anonimo.get("/")

    assert respuesta.status_code == 200
    assert "default-src 'self'" in respuesta.headers["Content-Security-Policy"]
    assert respuesta.headers["X-Frame-Options"] == "DENY"
