"""Lo que entra y sale por la API."""

from datetime import datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints

from app.modelos import Categoria, EstadoLead, EstadoTarea, TipoMensaje


def _email(valor: str) -> str:
    return valor.lower()


Linea = Annotated[
    str, StringConstraints(strip_whitespace=True, max_length=120, pattern=r"^[^\x00-\x1f]*$")
]
Email = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, max_length=254, pattern=r"^[^\s@<>\x00-\x1f]+@[^\s@<>]+\.[^\s@<>]+$"
    ),
    AfterValidator(_email),
]
Texto = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=5000, pattern=r"^[^\x00]*$"),
]


class LeadNuevo(BaseModel):
    nombre: Annotated[Linea, Field(min_length=1)]
    email: Email
    empresa: Linea = ""
    mensaje: Texto


class Clave(BaseModel):
    clave: str = Field(max_length=500)


class Salida(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class LeadResumen(Salida):
    id: int
    nombre: str
    empresa: str
    email: str
    estado: EstadoLead
    puntuacion: int | None
    categoria: Categoria | None
    creado: datetime


class TareaSalida(Salida):
    id: int
    agente: str
    titulo: str
    lead_id: int | None
    estado: EstadoTarea
    fase: str
    progreso: int
    intentos: int
    error: str
    creada: datetime
    inicio: datetime | None
    fin: datetime | None


class MensajeSalida(Salida):
    id: int
    lead_id: int
    tipo: TipoMensaje
    asunto: str
    cuerpo: str
    creado: datetime
    enviado: datetime | None


class LeadDetalle(LeadResumen):
    mensaje: str
    resumen: str
    motivo: str
    crm_id: str | None
    crm_enlace: str | None
    tareas: list[TareaSalida]
    mensajes: list[MensajeSalida]


class AgenteSalida(BaseModel):
    clave: str
    nombre: str
    puesto: str


class Pendiente(BaseModel):
    """Un borrador que espera a que una persona lo revise."""

    mensaje_id: int
    lead_id: int
    nombre: str
    tipo: TipoMensaje
    asunto: str
    categoria: Categoria | None


class Panel(BaseModel):
    hora: datetime
    empresa: str
    ia: str
    agentes: list[AgenteSalida]
    tareas: list[TareaSalida]
    pendientes: list[Pendiente]
    total_pendientes: int
    total_leads: int
    total_calientes: int
    total_en_cola: int
    total_fallidas: int
