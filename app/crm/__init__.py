from functools import lru_cache

from app.config import ajustes
from app.crm.base import CRM
from app.crm.odoo import CRMOdoo
from app.crm.simulado import CRMSimulado


@lru_cache
def crm() -> CRM:
    return CRMOdoo() if ajustes().crm_proveedor == "odoo" else CRMSimulado()
