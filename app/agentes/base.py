"""Qué es un agente.

Un agente hace su trabajo en dos pasos, para no dejar nunca datos a medias:

1. `trabajar`: piensa, llama a la IA o a otros servicios y va avisando de la fase en la que está.
2. `guardar`: escribe el resultado y dice qué agentes siguen. Todo en una sola transacción.
"""

import re
from abc import ABC, abstractmethod
from collections.abc import Callable
from typing import Any, ClassVar

from sqlalchemy.orm import Session

from app.ia.base import Borrador, DatosLead, RespuestaIAInvalida
from app.modelos import Lead

Avisar = Callable[[str], None]


class Agente(ABC):
    clave: ClassVar[str]
    nombre: ClassVar[str]
    puesto: ClassVar[str]
    fases: ClassVar[tuple[str, ...]]

    @abstractmethod
    def titulo(self, lead: Lead) -> str: ...

    @abstractmethod
    def trabajar(self, lead: DatosLead, fase: Avisar) -> Any: ...

    @abstractmethod
    def guardar(self, sesion: Session, lead: Lead, resultado: Any) -> list[str]:
        """Devuelve las claves de los agentes que continúan el trabajo."""


def revisar_borrador(borrador: Borrador) -> Borrador:
    """Frena lo que un mensaje malicioso podría colar en el correo: enlaces y direcciones."""
    if re.search(
        r"https?://|www\.|\S+@\S+\.\S+", f"{borrador.asunto} {borrador.cuerpo}", re.IGNORECASE
    ):
        raise RespuestaIAInvalida("El borrador llevaba un enlace o un correo y se ha descartado.")
    return borrador
