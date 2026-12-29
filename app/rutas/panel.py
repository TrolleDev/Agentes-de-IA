from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.agentes import AGENTES
from app.config import ajustes
from app.db import sesion_http
from app.esquemas import AgenteSalida, Panel, Pendiente, TareaSalida
from app.modelos import Categoria, EstadoLead, EstadoTarea, Lead, Mensaje, Tarea
from app.seguridad import exigir_acceso

rutas = APIRouter(prefix="/api", tags=["panel"], dependencies=[Depends(exigir_acceso)])


def progreso(tarea: Tarea) -> int:
    """Porcentaje de fases ya hechas."""
    if tarea.estado == EstadoTarea.TERMINADA:
        return 100
    agente = AGENTES.get(tarea.agente)
    if agente is None or tarea.fase not in agente.fases:
        return 0
    return round(100 * agente.fases.index(tarea.fase) / len(agente.fases))


def tarea_salida(tarea: Tarea) -> TareaSalida:
    campos = {c: getattr(tarea, c) for c in TareaSalida.model_fields if c != "progreso"}
    return TareaSalida(**campos, progreso=progreso(tarea))


@rutas.get("/panel")
def ver_panel(sesion: Annotated[Session, Depends(sesion_http)]) -> Panel:
    """Todo lo que necesita la oficina en una sola petición."""
    # Lo que se mueve va primero, después los fallos y al final lo terminado.
    orden = case(
        (Tarea.estado == EstadoTarea.EN_CURSO, 0),
        (Tarea.estado == EstadoTarea.EN_COLA, 1),
        (Tarea.estado == EstadoTarea.FALLIDA, 2),
        else_=3,
    )
    tareas = sesion.scalars(select(Tarea).order_by(orden, Tarea.id.desc()).limit(40))
    sin_enviar = (Mensaje.enviado.is_(None), Lead.estado != EstadoLead.CERRADO)
    pendientes = sesion.execute(
        select(Mensaje, Lead)
        .join(Lead)
        .where(*sin_enviar)
        .order_by(Lead.puntuacion.desc(), Mensaje.id)
        .limit(12)
    )

    def contar(*condiciones, tabla=Tarea) -> int:
        return sesion.scalar(select(func.count()).select_from(tabla).where(*condiciones))

    return Panel(
        hora=datetime.now(UTC),
        empresa=ajustes().empresa_nombre,
        ia="Gemini" if ajustes().ia_proveedor == "gemini" else "simulada",
        agentes=[
            AgenteSalida(clave=a.clave, nombre=a.nombre, puesto=a.puesto) for a in AGENTES.values()
        ],
        tareas=[tarea_salida(t) for t in tareas],
        pendientes=[
            Pendiente(
                mensaje_id=m.id,
                lead_id=lead.id,
                nombre=lead.nombre,
                tipo=m.tipo,
                asunto=m.asunto,
                categoria=lead.categoria,
            )
            for m, lead in pendientes
        ],
        total_pendientes=sesion.scalar(
            select(func.count()).select_from(Mensaje).join(Lead).where(*sin_enviar)
        ),
        total_leads=contar(tabla=Lead),
        total_calientes=contar(Lead.categoria == Categoria.CALIENTE, tabla=Lead),
        total_en_cola=contar(Tarea.estado == EstadoTarea.EN_COLA),
        total_fallidas=contar(Tarea.estado == EstadoTarea.FALLIDA),
    )
