"""Comprueba si la IA valora bien unos leads inventados con respuesta conocida.

Se ejecuta a mano (python -m app.evaluar), porque con Gemini gasta peticiones.
"""

import json
from pathlib import Path

from app.agentes.analista import categoria_de
from app.ia import ia
from app.ia.base import DatosLead


def evaluar() -> tuple[int, int]:
    casos = json.loads(Path("evaluacion/casos.json").read_text(encoding="utf-8"))
    aciertos = 0
    for n, caso in enumerate(casos, 1):
        lead = DatosLead(n, "Persona de prueba", "prueba@correo.example", "", caso["mensaje"])
        resultado = ia().cualificar(lead)
        categoria = categoria_de(resultado.puntuacion)
        bien = categoria in caso["espera"]
        aciertos += bien
        marca = "BIEN" if bien else "MAL "
        print(f"{marca} {resultado.puntuacion:3} {categoria:9} {caso['mensaje'][:70]}")
    print(f"\n{aciertos} aciertos de {len(casos)}")
    return aciertos, len(casos)


if __name__ == "__main__":
    evaluar()
