# Lo ejecuta preparar.sh dentro de Odoo ("odoo shell"), que ya trae la variable `env`.
import os

env = env(context={"no_reset_password": True})  # noqa: F821

# Estos módulos vienen activados y consultan en internet los datos de cada lead y visitante.
externos = env["ir.module.module"].search(
    [("name", "in", ["crm_iap_enrich", "crm_iap_mine"]), ("state", "=", "installed")]
)
if externos:
    externos.button_immediate_uninstall()
    env = env(user=env.uid)  # la desinstalación recarga Odoo

empresa = env.company
empresa.name = os.environ["EMPRESA"]
euro = env["res.currency"].with_context(active_test=False).search([("name", "=", "EUR")])
euro.active = True
if not env["crm.lead"].search_count([]):
    empresa.currency_id = euro

admin = env.ref("base.user_admin")
admin.write({"password": os.environ["CLAVE_ADMIN"], "lang": "es_ES", "tz": "Europe/Madrid"})

# Los agentes entran con su propio usuario, que solo puede trabajar en ventas.
agentes = env["res.users"].search([("login", "=", "agentes")])
if not agentes:
    agentes = env["res.users"].create({"name": "Agentes de IA", "login": "agentes"})
agentes.write(
    {
        "lang": "es_ES",
        "group_ids": [
            (
                6,
                0,
                [
                    env.ref("base.group_user").id,
                    env.ref("sales_team.group_sale_salesman_all_leads").id,
                ],
            )
        ],
    }
)
env["res.users.apikeys"].search([("user_id", "=", agentes.id)]).unlink()
clave = env(user=agentes.id, su=True)["res.users.apikeys"]._generate("rpc", "Agentes", None)
env.cr.commit()
print(f"CLAVE_ODOO={clave}")
