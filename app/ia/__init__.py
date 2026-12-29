from functools import lru_cache

from app.config import ajustes
from app.ia.base import IA
from app.ia.gemini import IAGemini
from app.ia.simulada import IASimulada


@lru_cache
def ia() -> IA:
    return IAGemini() if ajustes().ia_proveedor == "gemini" else IASimulada()
