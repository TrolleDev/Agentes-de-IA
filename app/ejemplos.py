"""Leads inventados para probar. Los dominios .example no existen: nadie recibirá nada."""

import random
import secrets

from app.esquemas import LeadNuevo

NOMBRES = """Marta Rubio, Iker Zabala, Lucía Ferrer, Samuel Ortiz, Noa Prieto, Héctor Molina, Carla Vidal,
Omar Benali, Elena Castro, Pau Serra, Irene Lozano, Bruna Sáez, Tomás Arce, Aitana Gil""".replace(
    "\n", " "
).split(", ")

EJEMPLOS = [
    (
        "Clínica Alameda",
        (
            "Somos una clínica con 14 empleados y queremos migrar el servidor a la nube antes de marzo. "
            "¿Nos podéis pasar presupuesto?"
        ),
    ),
    (
        "Talleres Zabala",
        (
            "Se nos ha caído el servidor dos veces este mes. Es urgente, queremos contratar un "
            "mantenimiento."
        ),
    ),
    (
        "Ferrer Asesores",
        (
            "Me gustaría saber el precio aproximado de tener copias de seguridad y si hacéis alguna "
            "reunión previa."
        ),
    ),
    (
        "Posiciona Ya",
        "Tenemos una oferta exclusiva de SEO para que tu web salga la primera en Google.",
    ),
    (
        "",
        "Hola, estoy estudiando ASIR y busco empresa para las prácticas de este año.",
    ),
    (
        "Bodegas Molina",
        (
            "Abrimos tienda en línea en primavera y buscamos a alguien que lleve el servidor. "
            "Todavía estamos comparando opciones."
        ),
    ),
]


def lead_de_ejemplo() -> LeadNuevo:
    empresa, mensaje = random.choice(EJEMPLOS)
    return LeadNuevo(
        nombre=random.choice(NOMBRES),
        email=f"prueba-{secrets.token_hex(4)}@correo.example",
        empresa=empresa,
        mensaje=mensaje,
    )
