"""Celery: ejecuta las tareas en segundo plano, fuera de la API."""

import logging

from celery import Celery
from kombu.exceptions import OperationalError

from app import tareas
from app.config import ajustes

log = logging.getLogger(__name__)

celery = Celery("agentes", broker=ajustes().redis_url.get_secret_value())
celery.conf.update(
    task_ignore_result=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    broker_connection_retry_on_startup=True,
    broker_transport_options={"socket_connect_timeout": 2, "socket_timeout": 5},
    timezone="UTC",
    beat_schedule={
        "repasar": {"task": "repasar", "schedule": 15, "options": {"expires": 15}},
        "seguimientos": {"task": "seguimientos", "schedule": 600, "options": {"expires": 600}},
    },
)


def avisar(ids: list[int]) -> None:
    """Avisa a los trabajadores. Si Redis no responde, `repasar` lo hará más tarde."""
    for tarea_id in ids:
        try:
            ejecutar_tarea.apply_async((tarea_id,), retry=False, expires=60)
        except OperationalError:
            log.warning("Redis no responde: la tarea %s esperará al próximo repaso", tarea_id)
            return


@celery.task(name="ejecutar_tarea")
def ejecutar_tarea(tarea_id: int) -> None:
    avisar(tareas.ejecutar(tarea_id))


@celery.task(name="repasar")
def repasar() -> None:
    avisar(tareas.repasar())


@celery.task(name="seguimientos")
def seguimientos() -> None:
    avisar(tareas.buscar_seguimientos())
