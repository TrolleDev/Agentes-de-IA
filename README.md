# Agentes de IA para una empresa

Una oficina de agentes de IA que atiende a los posibles clientes (leads) de una empresa: los valora, les prepara la respuesta, los apunta en el CRM y propone un seguimiento si no contestan. Todo se ve en un panel, y corre en un servidor propio en AWS con la seguridad como parte del proyecto.

![Panel con la oficina, los agentes y la lista de tareas](docs/oficina.png)

## Los agentes

| Agente | Qué hace | Fases |
|---|---|---|
| Vera, analista | Pone nota al lead de 0 a 100 y explica por qué | Leyendo, Analizando, Puntuando |
| Bruno, redactor | Escribe el borrador de la respuesta | Preparando, Escribiendo, Revisando |
| Carmen, archivera | Lo apunta en el CRM: Odoo o uno simulado | Buscando ficha, Guardando |
| Nico, seguimiento | Vuelve a escribir a quien no contesta | Repasando, Escribiendo, Revisando |

**Ningún agente envía correos.** Dejan borradores, y una persona los revisa, los envía y lo marca en el panel.

## Cómo funciona

```mermaid
flowchart LR
  F["Formulario o panel"] --> API["API (FastAPI)"]
  API --> BD[("PostgreSQL")]
  API --> R[("Redis, avisos")]
  R --> T["Trabajador (Celery)"]
  T --> BD
  T --> IA["IA: Gemini o simulada"]
  T --> CRM["CRM: Odoo o simulado"]
```

- **La base de datos manda y la cola solo avisa.** Si Redis pierde un aviso, se repite. Si llega dos veces, la tarea se hace una sola vez.
- **Si algo falla, no se pierde.** Los fallos temporales se reintentan hasta tres veces y después esperan en la sala de averías, con un botón para reintentar.
- **La IA se puede cambiar.** Los agentes no saben si hablan con Gemini o con la simulada.

## Ponerlo en marcha

```bash
cp .env.example .env     # y rellena las dos claves, como explica el propio fichero
chmod 600 .env
docker compose up -d
```

El panel queda en `http://127.0.0.1:8000`. Desde otro ordenador se abre con un túnel SSH:

```bash
ssh -L 8000:127.0.0.1:8000 usuario@servidor
```

La clave para entrar es `CLAVE_API`. Para usar IA de verdad, pon en el `.env` la clave de [Google AI Studio](https://aistudio.google.com/apikey) en `GEMINI_API_KEY`, cambia `IA_PROVEEDOR` a `gemini` y repite `docker compose up -d`.

Para comprobar si la IA valora bien, con ocho casos de respuesta conocida:

```bash
docker compose exec trabajador python -m app.evaluar
```

## Conectar Odoo

Odoo Community es gratuito y corre en el mismo servidor, con su propia base de datos y su propio usuario en PostgreSQL. Necesita unos 6 GB libres de disco para instalarse.

```bash
./odoo/preparar.sh
```

El script crea la base de datos, instala el CRM, da de alta un usuario para los agentes que solo tiene permisos de ventas, conecta los agentes y pasa a Odoo los leads anteriores. Se puede repetir sin perder datos. También desinstala dos módulos que consultan en internet los datos de cada lead.

Odoo queda en `http://127.0.0.1:8069`, con el usuario `admin` y la clave `ODOO_ADMIN_PASSWORD` del `.env`. Con el túnel, añade `-L 8069:127.0.0.1:8069`.

![Leads de los agentes en Odoo](docs/odoo.png)

Si en Odoo marcas un lead como ganado o perdido, Nico deja de escribirle.

## Enviar un lead desde una web

```bash
curl -X POST http://127.0.0.1:8000/api/leads \
  -H "X-API-Key: $CLAVE_API" -H "Content-Type: application/json" \
  -d '{"nombre": "Marta", "email": "marta@clinica.example", "mensaje": "Queremos un presupuesto"}'
```

La clave no debe estar en el código de la página: la petición la hace el servidor de la web. Toda la API está explicada en `/docs`.

## Seguridad

- Solo se publica un puerto, y en `127.0.0.1`. PostgreSQL y Redis están en una red sin salida a internet.
- La API y el panel piden clave. La sesión va en una cookie que el código de la página no puede leer.
- Los contenedores no son root, su disco es de solo lectura y tienen límites de memoria y procesos.
- El mensaje de un lead lo escribe un desconocido, así que se trata como un dato y no como una orden: la respuesta de la IA se valida, los borradores con enlaces o correos se descartan y una persona tiene la última palabra. El correo del lead no se envía a la IA.
- Cada versión pasa por Trivy, que busca vulnerabilidades conocidas en la imagen.

## Contratar a otro agente

1. Crea su clase en `app/agentes/`, con su nombre, sus fases y sus dos pasos: `trabajar` y `guardar`.
2. Añádela a la lista de `app/agentes/__init__.py`.
3. Haz que otro agente la devuelva en `guardar`, o encárgale tareas desde una ruta nueva.

Aparecerá en la cafetería del panel. Para darle sala propia, añádela en `app/panel/oficina.js`.

## Desarrollo

Las pruebas necesitan un PostgreSQL y borran sus datos, por eso el nombre de la base tiene que acabar en `_pruebas`:

```bash
docker run -d --name pruebas -p 127.0.0.1:5433:5432 \
  -e POSTGRES_PASSWORD=pruebas -e POSTGRES_DB=agentes_pruebas postgres:18-alpine
export BASE_DATOS_URL=postgresql+psycopg://postgres:pruebas@127.0.0.1:5433/agentes_pruebas

python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
pytest
```

Con cada push, GitHub revisa el estilo, pasa las pruebas, arranca todos los contenedores, comprueba que un lead llega al CRM y busca vulnerabilidades. Desde `main`, además, publica la imagen en `ghcr.io/trolledev/agentes-de-ia`.

Las fuentes del panel son [Jersey 10](https://fonts.google.com/specimen/Jersey+10) y [Atkinson Hyperlegible Next](https://www.brailleinstitute.org/freefont/), con licencia OFL.
