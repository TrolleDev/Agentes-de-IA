from alembic import context

from app.db import motor
from app.modelos import Base

if context.is_offline_mode():
    raise SystemExit("Las migraciones necesitan una base de datos en marcha")

with motor().connect() as conexion:
    context.configure(connection=conexion, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
