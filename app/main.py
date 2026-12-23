from fastapi import FastAPI

app = FastAPI(title="Agentes de IA")


@app.get("/salud")
def salud() -> dict[str, str]:
    """Responde si la API está viva. La usarán Docker y Uptime Kuma."""
    return {"estado": "ok"}
