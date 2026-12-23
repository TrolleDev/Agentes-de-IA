# Agentes de IA

Agentes de IA alojados en un servidor propio en AWS, con el despliegue automatizado y la seguridad como parte del proyecto.

> En construcción. De momento está la base: una API mínima, sus pruebas y la automatización.

## Qué hay

| Carpeta | Contenido |
|---|---|
| `app/` | API con FastAPI. Por ahora solo `/salud` |
| `tests/` | Pruebas de la API |
| `.github/workflows/ci.yml` | Lo que se ejecuta con cada `git push` |

## Probarlo en local

```bash
python -m venv .venv
source .venv/bin/activate        # en Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
pytest
uvicorn app.main:app --reload    # http://127.0.0.1:8000/docs
```

## Qué pasa con cada push

1. **Pruebas:** estilo con Ruff y pruebas con pytest.
2. **Imagen:** se crea, se arranca, se comprueba que responde y Trivy busca vulnerabilidades.
3. **Publicación:** solo desde `main`, en `ghcr.io/trolledev/agentes-de-ia`.
