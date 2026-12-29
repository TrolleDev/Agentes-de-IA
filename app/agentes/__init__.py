"""La plantilla. Para contratar a otro agente: crea su clase y añádela a esta lista."""

from app.agentes.analista import Analista
from app.agentes.archivera import Archivera
from app.agentes.base import Agente
from app.agentes.redactor import Redactor
from app.agentes.seguimiento import Seguimiento

AGENTES: dict[str, Agente] = {
    a.clave: a for a in (Analista(), Redactor(), Archivera(), Seguimiento())
}
