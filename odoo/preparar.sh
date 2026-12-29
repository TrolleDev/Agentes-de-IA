#!/usr/bin/env bash
# Pone Odoo en marcha y lo conecta con los agentes. Se puede repetir: no borra datos.
# Uso, desde la carpeta del proyecto: ./odoo/preparar.sh
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077

LIBRE_MINIMO_GB=6

leer() { sed -n "s/^$1=//p" .env | tail -1 | sed 's/^"\(.*\)"$/\1/'; }

# Cambia una línea del .env o la añade. El valor llega por el entorno: así no se ve en la lista de procesos.
poner() {
  NOMBRE="$1" VALOR="$2" awk '
    BEGIN { n = ENVIRON["NOMBRE"]; v = ENVIRON["VALOR"] }
    index($0, n "=") == 1 { if (!hecho) print n "=" v; hecho = 1; next }
    { print }
    END { if (!hecho) print n "=" v }' .env > .env.nuevo
  mv .env.nuevo .env
}

[ -f .env ] || { echo "Falta el fichero .env"; exit 1; }

if ! docker image inspect odoo:20 > /dev/null 2>&1; then
  libre=$(df --output=avail -BG "$(docker info --format '{{.DockerRootDir}}')" 2> /dev/null | tail -1 | tr -dc 0-9 || true)
  if [ -n "$libre" ] && [ "$libre" -lt "$LIBRE_MINIMO_GB" ]; then
    echo "Quedan $libre GB libres y Odoo necesita al menos $LIBRE_MINIMO_GB. Amplía el disco antes de seguir."
    exit 1
  fi
fi

for clave in ODOO_BD_PASSWORD ODOO_ADMIN_PASSWORD; do
  [ -n "$(leer "$clave")" ] || poner "$clave" "$(openssl rand -hex 24)"
done
poner COMPOSE_PROFILES odoo

echo "1/4 Base de datos"
docker compose up -d --wait base-datos
sql() { docker compose exec -T base-datos psql -v ON_ERROR_STOP=1 -qAt -U agentes "$@"; }
[ "$(sql -d agentes -c "SELECT 1 FROM pg_roles WHERE rolname = 'odoo'")" = 1 ] || sql -d agentes -c "CREATE ROLE odoo LOGIN"
printf "ALTER ROLE odoo PASSWORD '%s';\n" "$(leer ODOO_BD_PASSWORD)" | sql -d agentes
[ "$(sql -d agentes -c "SELECT 1 FROM pg_database WHERE datname = 'odoo'")" = 1 ] ||
  sql -d agentes -c "CREATE DATABASE odoo OWNER odoo TEMPLATE template0 ENCODING 'UTF8'"
# Cada aplicación, solo en su base de datos
sql -d agentes -c "REVOKE CONNECT ON DATABASE agentes FROM PUBLIC; REVOKE CONNECT ON DATABASE odoo FROM PUBLIC"

echo "2/4 Instalar Odoo (la primera vez tarda unos minutos)"
if [ "$(sql -d odoo -c "SELECT to_regclass('crm_lead') IS NOT NULL")" != t ]; then
  docker compose run --rm odoo odoo -d odoo -i crm --without-demo=True --load-language=es_ES \
    --stop-after-init --no-http --log-level=warn
fi

echo "3/4 Usuario de los agentes"
empresa=$(leer EMPRESA_NOMBRE)
EMPRESA="${empresa:-Mi empresa}" CLAVE_ADMIN="$(leer ODOO_ADMIN_PASSWORD)"
export EMPRESA CLAVE_ADMIN
clave=$(docker compose run --rm -T -e EMPRESA -e CLAVE_ADMIN odoo odoo shell -d odoo --no-http --log-level=error \
  < odoo/preparar.py | sed -n 's/.*CLAVE_ODOO=\([[:alnum:]_.-]*\).*/\1/p')
[ -n "$clave" ] || { echo "Odoo no ha creado la clave de los agentes"; exit 1; }
poner ODOO_API_KEY "$clave"
poner CRM_PROVEEDOR odoo

echo "4/4 Arrancar"
docker compose up -d
docker compose up -d --wait odoo
docker compose exec -T trabajador python -m app.archivar_pendientes

echo "Listo. Odoo está en http://127.0.0.1:8069 (por el túnel), con el usuario admin y la clave ODOO_ADMIN_PASSWORD del .env"
