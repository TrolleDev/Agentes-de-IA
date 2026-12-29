"""Tablas de la base de datos."""

from datetime import datetime
from enum import StrEnum
from typing import ClassVar

from sqlalchemy import CheckConstraint, DateTime, Enum, ForeignKey, Index, String, Text, func, text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class EstadoLead(StrEnum):
    NUEVO = "nuevo"
    CUALIFICADO = "cualificado"
    SINCRONIZADO = "sincronizado"
    EN_SEGUIMIENTO = "en_seguimiento"
    CERRADO = "cerrado"


class Categoria(StrEnum):
    CALIENTE = "caliente"
    TEMPLADO = "templado"
    FRIO = "frio"


class EstadoTarea(StrEnum):
    EN_COLA = "en_cola"
    EN_CURSO = "en_curso"
    TERMINADA = "terminada"
    FALLIDA = "fallida"


class TipoMensaje(StrEnum):
    RESPUESTA = "respuesta"
    SEGUIMIENTO = "seguimiento"


def columna_enum(tipo: type[StrEnum]) -> Enum:
    """Guarda el valor como texto, con una restricción que rechaza los que no existen."""
    return Enum(
        tipo,
        native_enum=False,
        create_constraint=True,
        length=20,
        name=tipo.__name__.lower(),
        values_callable=lambda valores: [v.value for v in valores],
    )


# Se usa también al crear tareas, y PostgreSQL exige que sea idéntica en los dos sitios.
TAREA_ABIERTA = text("estado IN ('en_cola', 'en_curso')")


class Base(DeclarativeBase):
    type_annotation_map: ClassVar = {datetime: DateTime(timezone=True)}


class Lead(Base):
    """Un posible cliente que ha escrito a la empresa."""

    __tablename__ = "leads"
    __table_args__ = (CheckConstraint("puntuacion BETWEEN 0 AND 100", name="puntuacion_valida"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(254), unique=True)
    empresa: Mapped[str] = mapped_column(String(120), default="")
    mensaje: Mapped[str] = mapped_column(Text)
    estado: Mapped[EstadoLead] = mapped_column(
        columna_enum(EstadoLead), default=EstadoLead.NUEVO, index=True
    )
    puntuacion: Mapped[int | None]
    categoria: Mapped[Categoria | None] = mapped_column(columna_enum(Categoria))
    resumen: Mapped[str] = mapped_column(Text, default="")
    motivo: Mapped[str] = mapped_column(Text, default="")
    crm_id: Mapped[str | None] = mapped_column(String(60))
    creado: Mapped[datetime] = mapped_column(server_default=func.now())

    tareas: Mapped[list[Tarea]] = relationship(back_populates="lead", order_by="Tarea.id")
    mensajes: Mapped[list[Mensaje]] = relationship(back_populates="lead", order_by="Mensaje.id")


class Tarea(Base):
    """Un encargo para un agente. Es lo que se ve en la lista del panel."""

    __tablename__ = "tareas"
    __table_args__ = (
        # Un agente no puede tener dos veces el mismo encargo abierto para el mismo lead.
        Index(
            "tarea_abierta_unica",
            "agente",
            "lead_id",
            unique=True,
            postgresql_where=TAREA_ABIERTA,
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    agente: Mapped[str] = mapped_column(String(40))
    titulo: Mapped[str] = mapped_column(String(200))
    # Vacío en los agentes que no trabajen con leads.
    lead_id: Mapped[int | None] = mapped_column(ForeignKey("leads.id"), index=True)
    estado: Mapped[EstadoTarea] = mapped_column(
        columna_enum(EstadoTarea), default=EstadoTarea.EN_COLA, index=True
    )
    fase: Mapped[str] = mapped_column(String(40), default="")
    intentos: Mapped[int] = mapped_column(default=0)
    error: Mapped[str] = mapped_column(Text, default="")
    creada: Mapped[datetime] = mapped_column(server_default=func.now())
    disponible: Mapped[datetime] = mapped_column(server_default=func.now())
    actualizada: Mapped[datetime] = mapped_column(server_default=func.now())
    inicio: Mapped[datetime | None]
    fin: Mapped[datetime | None]

    lead: Mapped[Lead | None] = relationship(back_populates="tareas")


class Mensaje(Base):
    """Un borrador de correo. Ningún agente envía nada: lo revisa y lo envía una persona."""

    __tablename__ = "mensajes"

    id: Mapped[int] = mapped_column(primary_key=True)
    lead_id: Mapped[int] = mapped_column(ForeignKey("leads.id"), index=True)
    tipo: Mapped[TipoMensaje] = mapped_column(columna_enum(TipoMensaje))
    asunto: Mapped[str] = mapped_column(String(200))
    cuerpo: Mapped[str] = mapped_column(Text)
    creado: Mapped[datetime] = mapped_column(server_default=func.now())
    enviado: Mapped[datetime | None]

    lead: Mapped[Lead] = relationship(back_populates="mensajes")


class ContactoCRM(Base):
    """La agenda del CRM simulado. Con un CRM de verdad, esta tabla no se usa."""

    __tablename__ = "crm_contactos"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    nombre: Mapped[str] = mapped_column(String(120))
    empresa: Mapped[str] = mapped_column(String(120))
    notas: Mapped[str] = mapped_column(Text)
