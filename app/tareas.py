"""El ciclo de vida de una tarea: crearla, ejecutarla, reintentarla y rescatarla.

La base de datos manda y la cola solo avisa. Si Redis pierde un aviso, `repasar` lo repite; si un
aviso llega dos veces, solo el primero consigue la tarea.
"""

import logging
import time
from datetime import UTC, datetime, timedelta

from sqlalchemy import exists, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import InterfaceError, OperationalError
from sqlalchemy.orm import Session

from app.agentes import AGENTES
from app.config import ajustes
from app.db import abrir_sesion
from app.errores import ErrorDefinitivo, ErrorTemporal
from app.ia.base import DatosLead
from app.modelos import (
    TAREA_ABIERTA,
    Categoria,
    EstadoLead,
    EstadoTarea,
    Lead,
    Mensaje,
    Tarea,
    TipoMensaje,
)

log = logging.getLogger(__name__)

MAX_INTENTOS = 3
SIN_NOTICIAS = timedelta(minutes=5)
# Lo que da SQLAlchemy cuando la base de datos se corta, por ejemplo durante la copia diaria
CORTE = (OperationalError, InterfaceError)
ESPERAS_CORTE = (1, 2, 4, 8, 15, 30)


def ahora() -> datetime:
    return datetime.now(UTC)


def crear_tarea(sesion: Session, agente: str, lead: Lead) -> int | None:
    """Apunta la tarea y devuelve su id, o None si ese encargo ya está abierto."""
    return sesion.scalar(
        insert(Tarea)
        .values(agente=agente, titulo=AGENTES[agente].titulo(lead), lead_id=lead.id)
        .on_conflict_do_nothing(
            index_elements=[Tarea.agente, Tarea.lead_id],
            index_where=TAREA_ABIERTA,
        )
        .returning(Tarea.id)
    )


def ejecutar(tarea_id: int) -> list[int]:
    """Hace una tarea y devuelve los ids de las que han salido de ella."""
    with abrir_sesion() as sesion, sesion.begin():
        # Solo un trabajador consigue pasarla de "en cola" a "en curso".
        tarea = sesion.scalar(
            update(Tarea)
            .where(
                Tarea.id == tarea_id,
                Tarea.estado == EstadoTarea.EN_COLA,
                Tarea.disponible <= func.now(),
            )
            .values(
                estado=EstadoTarea.EN_CURSO,
                intentos=Tarea.intentos + 1,
                inicio=func.now(),
                actualizada=func.now(),
                error="",
            )
            .returning(Tarea)
        )
        if tarea is None:
            return []
        datos = _datos_lead(sesion, tarea.lead)

    agente = AGENTES[tarea.agente]
    try:
        resultado = agente.trabajar(datos, lambda fase: _cambiar_fase(tarea, fase))
        with abrir_sesion() as sesion, sesion.begin():
            if not _cerrar(sesion, tarea, estado=EstadoTarea.TERMINADA, fin=func.now()):
                return []
            lead = sesion.get_one(Lead, tarea.lead_id, with_for_update=True)
            siguientes = agente.guardar(sesion, lead, resultado)
            nuevas = [crear_tarea(sesion, clave, lead) for clave in siguientes]
        return [n for n in nuevas if n is not None]
    except ErrorTemporal as e:
        _reintentar_o_fallar(tarea, str(e))
    except ErrorDefinitivo as e:
        _fallar(tarea, str(e))
    except CORTE:
        log.warning("La base de datos se ha cortado durante la tarea %s", tarea.id)
        _reintentar_o_fallar(tarea, "La base de datos se ha cortado un momento.")
    except Exception:
        # El detalle va al registro, no al panel: podría llevar datos internos.
        log.exception("Fallo inesperado en la tarea %s", tarea.id)
        _fallar(tarea, "Fallo inesperado. El detalle está en el registro del trabajador.")
    return []


def _datos_lead(sesion: Session, lead: Lead) -> DatosLead:
    return DatosLead(
        id=lead.id,
        nombre=lead.nombre,
        email=lead.email,
        empresa=lead.empresa,
        mensaje=lead.mensaje,
        puntuacion=lead.puntuacion,
        resumen=lead.resumen,
        motivo=lead.motivo,
        crm_id=lead.crm_id,
        enviados=tuple(m.cuerpo for m in lead.mensajes if m.enviado),
    )


def _es_mia(tarea: Tarea):
    """Evita que un trabajador dado por perdido pise al que ha heredado su tarea."""
    return (
        Tarea.id == tarea.id,
        Tarea.estado == EstadoTarea.EN_CURSO,
        Tarea.intentos == tarea.intentos,
    )


def _cambiar_fase(tarea: Tarea, fase: str) -> None:
    with abrir_sesion() as sesion, sesion.begin():
        sesion.execute(
            update(Tarea).where(*_es_mia(tarea)).values(fase=fase, actualizada=func.now())
        )
    time.sleep(ajustes().pausa_fases)


def _cerrar(sesion: Session, tarea: Tarea, **valores) -> bool:
    orden = update(Tarea).where(*_es_mia(tarea)).values(actualizada=func.now(), **valores)
    return sesion.execute(orden).rowcount == 1


def _apuntar(tarea: Tarea, **valores) -> None:
    """Apunta cómo ha acabado un intento fallido. Si la base está cortada, espera a que vuelva.

    Si no vuelve en un minuto se deja: `repasar` rescatará la tarea más tarde.
    """
    for espera in (*ESPERAS_CORTE, None):
        try:
            with abrir_sesion() as sesion, sesion.begin():
                _cerrar(sesion, tarea, **valores)
            return
        except CORTE:
            if espera is None:
                log.warning("La tarea %s queda pendiente de rescate", tarea.id)
                return
            time.sleep(espera)


def _fallar(tarea: Tarea, error: str) -> None:
    _apuntar(tarea, estado=EstadoTarea.FALLIDA, error=error, fin=func.now())


def _reintentar_o_fallar(tarea: Tarea, error: str) -> None:
    if tarea.intentos >= MAX_INTENTOS:
        _fallar(tarea, error)
        return
    # 30 segundos tras el primer fallo y 2 minutos tras el segundo
    espera = timedelta(seconds=30 * 4 ** (tarea.intentos - 1))
    _apuntar(
        tarea,
        estado=EstadoTarea.EN_COLA,
        fase="",
        error=error,
        disponible=ahora() + espera,
    )


def repasar() -> list[int]:
    """Rescata tareas abandonadas y devuelve las que esperan, para volver a avisar de ellas."""
    with abrir_sesion() as sesion, sesion.begin():
        perdidas = (
            Tarea.estado == EstadoTarea.EN_CURSO,
            Tarea.actualizada < ahora() - SIN_NOTICIAS,
        )
        sesion.execute(
            update(Tarea)
            .where(*perdidas, Tarea.intentos >= MAX_INTENTOS)
            .values(
                estado=EstadoTarea.FALLIDA,
                error="El trabajador se paró a mitad de la tarea.",
                fin=func.now(),
            )
        )
        sesion.execute(update(Tarea).where(*perdidas).values(estado=EstadoTarea.EN_COLA, fase=""))
        return list(
            sesion.scalars(
                select(Tarea.id)
                .where(Tarea.estado == EstadoTarea.EN_COLA, Tarea.disponible <= func.now())
                .order_by(Tarea.id)
                .limit(50)
            )
        )


def buscar_seguimientos() -> list[int]:
    """Encarga un seguimiento a los leads que llevan días sin contestar a un correo enviado."""
    limite = ahora() - timedelta(days=ajustes().dias_seguimiento)
    ultimo_envio = (
        select(func.max(Mensaje.enviado)).where(Mensaje.lead_id == Lead.id).scalar_subquery()
    )
    hechos = (
        select(func.count())
        .where(Mensaje.lead_id == Lead.id, Mensaje.tipo == TipoMensaje.SEGUIMIENTO)
        .scalar_subquery()
    )
    borrador_pendiente = exists().where(Mensaje.lead_id == Lead.id, Mensaje.enviado.is_(None))
    # Si el último intento falló, espera a que una persona pulse "Reintentar".
    fallo_pendiente = exists().where(
        Tarea.lead_id == Lead.id,
        Tarea.agente == "seguimiento",
        Tarea.estado == EstadoTarea.FALLIDA,
    )
    with abrir_sesion() as sesion, sesion.begin():
        leads = sesion.scalars(
            select(Lead).where(
                Lead.estado.in_((EstadoLead.SINCRONIZADO, EstadoLead.EN_SEGUIMIENTO)),
                Lead.categoria != Categoria.FRIO,
                ultimo_envio < limite,
                hechos < ajustes().max_seguimientos,
                ~borrador_pendiente,
                ~fallo_pendiente,
            )
        )
        nuevas = [crear_tarea(sesion, "seguimiento", lead) for lead in leads]
    return [n for n in nuevas if n is not None]
