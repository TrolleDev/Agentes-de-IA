# syntax=docker/dockerfile:1
FROM python:3.14-slim-trixie

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

WORKDIR /srv

# Primero las dependencias: si solo cambia tu código, Docker reutiliza esta capa
COPY requirements.txt .
# Después se quita pip: la API no lo usa y Trivy avisa de un fallo en una librería que lleva dentro
RUN pip install --no-cache-dir -r requirements.txt && pip uninstall --yes pip

# Usuario sin privilegios: si alguien ataca la API, no es root en el contenedor
RUN useradd --system --uid 1001 --no-create-home api

COPY alembic.ini .
COPY migraciones ./migraciones
COPY evaluacion ./evaluacion
COPY app ./app

USER api

EXPOSE 8000

# La misma imagen sirve para la API, el trabajador y las migraciones: compose.yaml cambia la orden
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
