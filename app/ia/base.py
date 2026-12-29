"""Lo que cualquier IA tiene que saber hacer. Cambiar de proveedor no toca a los agentes."""

from dataclasses import dataclass
from typing import Protocol

from pydantic import BaseModel, Field

from app.errores import ErrorTemporal


class Cualificacion(BaseModel):
    puntuacion: int = Field(ge=0, le=100, description="Interés comercial, de 0 a 100")
    resumen: str = Field(min_length=1, description="Qué pide la persona, en una frase")
    motivo: str = Field(min_length=1, description="Por qué esa puntuación, en una o dos frases")


class Borrador(BaseModel):
    asunto: str = Field(min_length=1, max_length=200)
    cuerpo: str = Field(min_length=1, max_length=5000)


@dataclass(frozen=True)
class DatosLead:
    id: int
    nombre: str
    email: str
    empresa: str
    mensaje: str
    puntuacion: int | None = None
    resumen: str = ""
    motivo: str = ""
    crm_id: str | None = None
    # Correos ya enviados, del más antiguo al más reciente
    enviados: tuple[str, ...] = ()


class RespuestaIAInvalida(ErrorTemporal):
    """La IA ha contestado algo que no sirve. Se vuelve a intentar."""


class IA(Protocol):
    def cualificar(self, lead: DatosLead) -> Cualificacion: ...

    def redactar_respuesta(self, lead: DatosLead) -> Borrador: ...

    def redactar_seguimiento(self, lead: DatosLead) -> Borrador: ...
