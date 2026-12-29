from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import pytest
from sqlalchemy import func, select, update
from sqlalchemy.exc import OperationalError

from app import tareas
from app.agentes import AGENTES
from app.errores import ErrorDefinitivo, ErrorTemporal
from app.modelos import EstadoTarea, Lead, Tarea


@pytest.fixture
def analista_falla(monkeypatch):
    def configurar(error):
        def trabajar(lead, fase):
            fase("Leyendo")
            raise error

        monkeypatch.setattr(AGENTES["analista"], "trabajar", trabajar)

    return configurar


def tarea_actual(sesion, tarea_id=1):
    sesion.expire_all()
    return sesion.get(Tarea, tarea_id)


def quitar_espera(sesion):
    sesion.execute(update(Tarea).values(disponible=func.now()))
    sesion.commit()


def test_dos_avisos_a_la_vez_y_solo_se_trabaja_una_vez(lead, sesion):
    with ThreadPoolExecutor(8) as hilos:
        resultados = list(hilos.map(tareas.ejecutar, [1] * 8))

    assert sum(bool(r) for r in resultados) == 1
    assert sesion.scalar(select(func.count(Tarea.id))) == 3


def test_un_fallo_temporal_se_reintenta_tres_veces(lead, sesion, analista_falla):
    analista_falla(ErrorTemporal("Gemini no está disponible."))

    for intento in (1, 2):
        tareas.ejecutar(1)
        tarea = tarea_actual(sesion)
        assert (tarea.estado, tarea.intentos) == (EstadoTarea.EN_COLA, intento)
        assert tareas.repasar() == []  # todavía le toca esperar
        quitar_espera(sesion)
        assert tareas.repasar() == [1]

    tareas.ejecutar(1)
    tarea = tarea_actual(sesion)
    assert tarea.estado == EstadoTarea.FALLIDA
    assert tarea.error == "Gemini no está disponible."


def test_un_fallo_definitivo_no_se_reintenta(lead, sesion, analista_falla):
    analista_falla(ErrorDefinitivo("Clave rechazada."))
    tareas.ejecutar(1)

    assert tarea_actual(sesion).estado == EstadoTarea.FALLIDA


def test_un_fallo_inesperado_no_ensena_detalles(lead, sesion, analista_falla):
    analista_falla(RuntimeError("postgresql://usuario:secreto@bd"))
    tareas.ejecutar(1)

    assert "secreto" not in tarea_actual(sesion).error


def test_reintentar_desde_el_panel(cliente, lead, sesion, analista_falla, monkeypatch, trabajar):
    with monkeypatch.context():
        analista_falla(ErrorDefinitivo("Clave rechazada."))
        trabajar()
        assert cliente.get("/api/panel").json()["total_fallidas"] == 1
        monkeypatch.undo()

    respuesta = cliente.post("/api/tareas/1/reintentar")
    assert respuesta.status_code == 202
    assert respuesta.json()["estado"] == "en_cola"
    assert cliente.post("/api/tareas/1/reintentar").status_code == 409

    tareas.ejecutar(1)
    assert tarea_actual(sesion).estado == EstadoTarea.TERMINADA


def test_se_rescata_la_tarea_de_un_trabajador_caido(lead, sesion):
    hace_rato = func.now() - timedelta(minutes=10)
    abandonada = {"estado": EstadoTarea.EN_CURSO, "intentos": 1, "actualizada": hace_rato}
    sesion.execute(update(Tarea).values(**abandonada))
    sesion.commit()

    assert tareas.repasar() == [1]

    sesion.execute(update(Tarea).values(**abandonada | {"intentos": 3}))
    sesion.commit()

    assert tareas.repasar() == []
    assert tarea_actual(sesion).estado == EstadoTarea.FALLIDA


def test_un_trabajador_lento_no_pisa_a_quien_heredo_su_tarea(lead, sesion, monkeypatch):
    analista = AGENTES["analista"]
    original = analista.trabajar

    def lento(datos, fase):
        resultado = original(datos, fase)
        # Mientras tanto, otro trabajador ha recogido la tarea.
        sesion.execute(update(Tarea).values(intentos=2))
        sesion.commit()
        return resultado

    monkeypatch.setattr(analista, "trabajar", lento)

    assert tareas.ejecutar(1) == []
    assert tarea_actual(sesion).estado == EstadoTarea.EN_CURSO
    assert sesion.get(Lead, lead).puntuacion is None


def corte():
    return OperationalError("UPDATE tareas", {}, Exception("the connection is closed"))


def test_un_corte_de_la_base_de_datos_se_reintenta(lead, sesion, monkeypatch):
    """Lo que pasa cuando la copia diaria para la base con una tarea a medias."""
    monkeypatch.setattr(tareas, "ESPERAS_CORTE", (0, 0))
    abrir = tareas.abrir_sesion
    # Falla al cambiar de fase y también la primera vez que intenta apuntarlo.
    fallos = iter([False, True, True])

    def abrir_con_cortes():
        if next(fallos, False):
            raise corte()
        return abrir()

    monkeypatch.setattr(tareas, "abrir_sesion", abrir_con_cortes)
    tareas.ejecutar(1)

    tarea = tarea_actual(sesion)
    assert (tarea.estado, tarea.intentos) == (EstadoTarea.EN_COLA, 1)
    assert "base de datos" in tarea.error


def test_si_la_base_no_vuelve_la_tarea_espera_al_rescate(lead, sesion, monkeypatch):
    monkeypatch.setattr(tareas, "ESPERAS_CORTE", (0, 0))
    abrir = tareas.abrir_sesion
    primera = iter([True])

    def abrir_solo_al_principio():
        if next(primera, False):
            return abrir()
        raise corte()

    monkeypatch.setattr(tareas, "abrir_sesion", abrir_solo_al_principio)
    assert tareas.ejecutar(1) == []

    assert tarea_actual(sesion).estado == EstadoTarea.EN_CURSO
