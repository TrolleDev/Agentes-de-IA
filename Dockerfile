# syntax=docker/dockerfile:1
FROM python:3.14-slim-trixie

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

WORKDIR /srv

# Primero las dependencias: si solo cambia tu código, Docker reutiliza esta capa
COPY requirements.txt .
# Después se quita pip: la API no lo usa y Trivy avisa de un fallo en una librería que lleva dentro
RUN pip install --no-cache-dir -r requirements.txt && pip uninstall --yes pip

COPY app ./app

# Usuario sin privilegios: si alguien ataca la API, no es root en el contenedor
RUN useradd --system --uid 1001 --no-create-home api
USER api

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/salud', timeout=2)"]

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
