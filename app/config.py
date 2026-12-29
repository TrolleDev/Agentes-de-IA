"""Configuración: todo lo que cambia entre un sitio y otro llega por variables de entorno."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings


class Ajustes(BaseSettings):
    base_datos_url: SecretStr
    redis_url: SecretStr
    # Protege la API y el panel. Con menos de 32 caracteres, la aplicación no arranca.
    clave_api: SecretStr = Field(min_length=32)

    ia_proveedor: Literal["simulada", "gemini"] = "simulada"
    gemini_api_key: SecretStr = SecretStr("")
    gemini_modelo: str = "gemini-3.5-flash-lite"

    empresa_nombre: str = "Mi empresa"
    empresa_descripcion: str = "Servicios informáticos para pequeñas y medianas empresas."

    # Segundos que cada agente se detiene en cada fase, para que dé tiempo a verlo en el panel.
    pausa_fases: float = Field(default=0, ge=0, le=10)
    dias_seguimiento: int = Field(default=3, ge=1)
    max_seguimientos: int = Field(default=2, ge=0)

    @model_validator(mode="after")
    def gemini_necesita_clave(self):
        if self.ia_proveedor == "gemini" and not self.gemini_api_key.get_secret_value():
            raise ValueError("IA_PROVEEDOR=gemini necesita GEMINI_API_KEY")
        return self


@lru_cache
def ajustes() -> Ajustes:
    return Ajustes()
