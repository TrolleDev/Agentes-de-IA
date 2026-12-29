from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.crm import crm
from app.db import sesion_http
from app.ejemplos import lead_de_ejemplo
from app.esquemas import LeadDetalle, LeadNuevo, LeadResumen, MensajeSalida, TareaSalida
from app.modelos import EstadoLead, EstadoTarea, Lead, Mensaje, Tarea
from app.rutas.panel import tarea_salida
from app.seguridad import exigir_acceso
from app.tareas import crear_tarea
from app.trabajador import avisar

rutas = APIRouter(prefix="/api", dependencies=[Depends(exigir_acceso)])
Sesion = Annotated[Session, Depends(sesion_http)]


def _guardar_lead(sesion: Session, datos: LeadNuevo) -> Lead:
    lead = Lead(**datos.model_dump())
    sesion.add(lead)
    try:
        sesion.flush()
    except IntegrityError as e:
        raise HTTPException(409, "Ya hay un lead con ese correo") from e
    sesion.refresh(lead)
    tarea_id = crear_tarea(sesion, "analista", lead)
    # Primero se guarda y después se avisa: el trabajador ya encontrará la tarea.
    sesion.commit()
    avisar([tarea_id])
    return lead


def _buscar_lead(sesion: Session, lead_id: int, *, bloquear: bool = True) -> Lead:
    lead = sesion.get(Lead, lead_id, with_for_update=bloquear)
    if lead is None:
        raise HTTPException(404, "Ese lead no existe")
    return lead


@rutas.post("/leads", status_code=201, tags=["leads"])
def recibir_lead(datos: LeadNuevo, sesion: Sesion) -> LeadResumen:
    """La entrada de todo: guarda el lead y se lo encarga a la analista."""
    return _guardar_lead(sesion, datos)


@rutas.post("/leads/ejemplo", status_code=201, tags=["leads"])
def crear_lead_de_ejemplo(sesion: Sesion) -> LeadResumen:
    """Crea un lead inventado para ver trabajar a los agentes."""
    return _guardar_lead(sesion, lead_de_ejemplo())


@rutas.get("/leads", tags=["leads"])
def listar_leads(
    sesion: Sesion,
    limite: Annotated[int, Query(ge=1, le=100)] = 50,
    antes_de: Annotated[int | None, Query(ge=1)] = None,
) -> list[LeadResumen]:
    """Del más nuevo al más antiguo. Para la página siguiente, `antes_de` = último id recibido."""
    consulta = select(Lead).order_by(Lead.id.desc()).limit(limite)
    if antes_de is not None:
        consulta = consulta.where(Lead.id < antes_de)
    return list(sesion.scalars(consulta))


@rutas.get("/leads/{lead_id}", tags=["leads"])
def ver_lead(lead_id: int, sesion: Sesion) -> LeadDetalle:
    lead = _buscar_lead(sesion, lead_id, bloquear=False)
    return LeadDetalle(
        **LeadResumen.model_validate(lead).model_dump(),
        mensaje=lead.mensaje,
        resumen=lead.resumen,
        motivo=lead.motivo,
        crm_id=lead.crm_id,
        crm_enlace=crm().enlace(lead.crm_id) if lead.crm_id else None,
        tareas=[tarea_salida(t) for t in lead.tareas],
        mensajes=[MensajeSalida.model_validate(m) for m in lead.mensajes],
    )


@rutas.post("/leads/{lead_id}/seguimiento", status_code=202, tags=["leads"])
def pedir_seguimiento(lead_id: int, sesion: Sesion) -> None:
    """Encarga un seguimiento ahora, sin esperar a que pasen los días."""
    lead = _buscar_lead(sesion, lead_id)
    if lead.estado not in (EstadoLead.SINCRONIZADO, EstadoLead.EN_SEGUIMIENTO):
        raise HTTPException(409, "Este lead no está listo para un seguimiento")
    if not any(m.enviado for m in lead.mensajes):
        raise HTTPException(409, "Primero hay que enviar la respuesta")
    if any(m.enviado is None for m in lead.mensajes):
        raise HTTPException(409, "Ya hay un borrador esperando tu revisión")
    tarea_id = crear_tarea(sesion, "seguimiento", lead)
    sesion.commit()
    if tarea_id is not None:
        avisar([tarea_id])


@rutas.post("/leads/{lead_id}/cerrar", status_code=204, tags=["leads"])
def cerrar_lead(lead_id: int, sesion: Sesion) -> None:
    lead = _buscar_lead(sesion, lead_id)
    if lead.estado in (EstadoLead.NUEVO, EstadoLead.CUALIFICADO):
        raise HTTPException(409, "Los agentes todavía están trabajando en este lead")
    lead.estado = EstadoLead.CERRADO
    sesion.commit()


@rutas.post("/mensajes/{mensaje_id}/enviado", status_code=204, tags=["mensajes"])
def marcar_enviado(mensaje_id: int, sesion: Sesion) -> None:
    """Lo pulsa la persona después de enviar el correo. Desde ahí se cuentan los días."""
    mensaje = sesion.get(Mensaje, mensaje_id)
    if mensaje is None:
        raise HTTPException(404, "Ese mensaje no existe")
    if mensaje.enviado is None:
        mensaje.enviado = func.now()
        sesion.commit()


@rutas.post("/tareas/{tarea_id}/reintentar", status_code=202, tags=["tareas"])
def reintentar(tarea_id: int, sesion: Sesion) -> TareaSalida:
    """Devuelve a la cola una tarea que ha fallado."""
    fallida = sesion.get(Tarea, tarea_id)
    if fallida is None:
        raise HTTPException(404, "Esa tarea no existe")
    try:
        tarea = sesion.scalar(
            update(Tarea)
            .where(Tarea.id == tarea_id, Tarea.estado == EstadoTarea.FALLIDA)
            .values(
                estado=EstadoTarea.EN_COLA,
                fase="",
                error="",
                intentos=0,
                disponible=func.now(),
                inicio=None,
                fin=None,
            )
            .returning(Tarea)
            .execution_options(populate_existing=True)
        )
        sesion.commit()
    except IntegrityError as e:
        raise HTTPException(409, "Ese encargo ya está otra vez en marcha") from e
    if tarea is None:
        raise HTTPException(409, "Solo se pueden reintentar las tareas que han fallado")
    avisar([tarea.id])
    return tarea_salida(tarea)
