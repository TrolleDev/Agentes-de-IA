// Pide los datos cada poco y mantiene al día la lista de tareas, los borradores y las fichas.

import { Oficina } from "./oficina.js";

const $ = (id) => document.getElementById(id);
const CADA = 1500;
const CATEGORIA = { caliente: "Caliente", templado: "Templado", frio: "Frío" };
const ESTADO_LEAD = { nuevo: "Nuevo", cualificado: "Cualificado", sincronizado: "En el CRM", en_seguimiento: "En seguimiento", cerrado: "Cerrado" };

let oficina, nombres = {}, reloj = 0, desfase = 0, dentro = false, leadAbierto = null, avisoReloj;

class SinAcceso extends Error {}

async function pedir(ruta, opciones = {}) {
  const r = await fetch(`/api${ruta}`, {
    signal: AbortSignal.timeout(10000),
    ...opciones,
    headers: opciones.body ? { "Content-Type": "application/json" } : {},
  });
  if (r.status === 401 && ruta !== "/sesion") throw new SinAcceso();
  if (!r.ok) {
    const { detail } = await r.json().catch(() => ({}));
    throw new Error(typeof detail === "string" ? detail : `El servidor ha respondido con un error (${r.status})`);
  }
  return r.status === 204 ? null : r.json();
}

// Crea un elemento. El texto entra siempre como texto, nunca como HTML: lo escriben desconocidos.
function crear(etiqueta, clase, ...hijos) {
  const e = document.createElement(etiqueta);
  if (clase) e.className = clase;
  e.append(...hijos.filter((h) => h !== null && h !== undefined));
  return e;
}

function boton(texto, clase, accion) {
  const b = crear("button", clase, texto);
  b.type = "button";
  b.addEventListener("click", () => accion(b));
  return b;
}

function avisar(texto) {
  $("aviso").textContent = texto;
  clearTimeout(avisoReloj);
  avisoReloj = setTimeout(() => ($("aviso").textContent = ""), 5000);
}

async function hacer(b, accion, hecho) {
  b.disabled = true;
  try {
    await accion();
    if (hecho) avisar(hecho);
    await refrescar();
    if (leadAbierto !== null) await abrirFicha(leadAbierto);
  } catch (e) {
    if (e instanceof SinAcceso) mostrarEntrada();
    else avisar(e.message);
  } finally {
    b.disabled = false;
  }
}

// --- Tiempos ---

const hora = (iso) => new Date(iso).toLocaleTimeString("es-ES", { hour: "2-digit", minute: "2-digit" });

function cuando(iso) {
  const hoy = new Date().toDateString() === new Date(iso).toDateString();
  const dia = new Date(iso).toLocaleDateString("es-ES", { day: "numeric", month: "short" });
  return hoy ? hora(iso) : `${dia}, ${hora(iso)}`;
}

function duracion(desde, hasta) {
  const s = Math.max(0, Math.round((hasta - new Date(desde)) / 1000));
  if (s < 60) return `${s} s`;
  if (s < 3600) return `${Math.floor(s / 60)} min`;
  if (s < 86400) return `${Math.floor(s / 3600)} h ${Math.floor((s % 3600) / 60)} min`;
  return `${Math.floor(s / 86400)} d`;
}

function describir(t) {
  const ahora = Date.now() + desfase;
  const quien = nombres[t.agente] ?? t.agente;
  switch (t.estado) {
    case "en_curso":
      return { fase: `${quien}: ${t.fase || "Empezando"} ${t.progreso} %`, tiempo: duracion(t.inicio, ahora), hora: `Desde ${hora(t.inicio)}` };
    case "en_cola":
      return { fase: t.error ? `${quien}: volverá a intentarlo` : `${quien}: en cola`, tiempo: duracion(t.creada, ahora), hora: `Llegó ${cuando(t.creada)}` };
    case "fallida":
      return { fase: `${quien}: ha fallado`, tiempo: t.inicio ? duracion(t.inicio, new Date(t.fin)) : "", hora: cuando(t.fin) };
    default:
      return { fase: `${quien}: terminado`, tiempo: duracion(t.inicio, new Date(t.fin)), hora: `Hecho ${cuando(t.fin)}` };
  }
}

// --- Listas. Se reutilizan las filas para no perder el foco del teclado en cada refresco. ---

function sincronizar(lista, datos, clave, nueva, rellenar) {
  const filas = new Map([...lista.children].map((li) => [li.dataset.clave, li]));
  datos.forEach((d, i) => {
    const id = String(clave(d));
    let li = filas.get(id);
    filas.delete(id);
    if (!li) {
      li = crear("li", "", nueva(d));
      li.dataset.clave = id;
    }
    rellenar(li.firstChild, d);
    if (lista.children[i] !== li) lista.insertBefore(li, lista.children[i] ?? null);
  });
  filas.forEach((li) => li.remove());
}

function poner(e, texto) {
  if (e.textContent !== texto) e.textContent = texto;
}

function pintarTareas(tareas) {
  sincronizar($("tareas"), tareas, (t) => t.id, (t) => {
    const b = boton("", "tarea", () => t.lead_id && abrirFicha(t.lead_id));
    b.append(crear("span", "titulo"), crear("span", "tiempo"), crear("span", "fase"), crear("span", "hora"));
    return b;
  }, (b, t) => {
    const d = describir(t);
    b.dataset.estado = t.estado;
    [t.titulo, d.tiempo, d.fase, d.hora].forEach((texto, i) => poner(b.children[i], texto));
  });
  $("sin-tareas").hidden = tareas.length > 0;
}

function pintarPendientes(p) {
  sincronizar($("pendientes"), p.pendientes, (m) => m.mensaje_id, (m) => {
    const b = boton("", "pendiente", () => abrirFicha(m.lead_id));
    b.append(crear("span", "quien"), crear("span", "asunto"), crear("span", "categoria"));
    return b;
  }, (b, m) => {
    b.children[2].dataset.valor = m.categoria;
    [m.nombre, m.asunto, CATEGORIA[m.categoria] ?? ""].forEach((texto, i) => poner(b.children[i], texto));
  });
  poner($("titulo-revision"), "Esperan tu revisión" + (p.total_pendientes ? ` (${p.total_pendientes})` : ""));
  $("sin-pendientes").hidden = p.pendientes.length > 0;
}

function pintar(p) {
  desfase = new Date(p.hora) - Date.now();
  nombres = Object.fromEntries(p.agentes.map((a) => [a.clave, a.nombre]));
  poner($("empresa"), p.empresa);
  document.title = `${p.empresa}: oficina de agentes`;
  poner($("estado-ia"), p.ia === "simulada" ? "IA simulada, sin gastar nada" : `Trabajando con ${p.ia}`);
  $("estado-ia").classList.remove("corte");
  oficina ??= new Oficina($("lienzo"), $("rotulos"));
  oficina.noche = document.documentElement.dataset.luz === "noche";
  oficina.actualizar(p);
  pintarTareas(p.tareas);
  pintarPendientes(p);
  poner($("total-leads"), String(p.total_leads));
  poner($("total-calientes"), String(p.total_calientes));
  poner($("total-cola"), String(p.total_en_cola));
  poner($("total-fallos"), String(p.total_fallidas));
  $("total-fallos").parentElement.classList.toggle("con-fallo", p.total_fallidas > 0);
}

// --- Ficha de un lead ---

async function abrirFicha(id) {
  let lead;
  try {
    lead = await pedir(`/leads/${id}`);
  } catch (e) {
    if (e instanceof SinAcceso) mostrarEntrada();
    else avisar(e.message);
    return;
  }
  leadAbierto = id;
  const ficha = $("ficha");
  ficha.replaceChildren(contenidoFicha(lead));
  if (!ficha.open) ficha.showModal();
}

function contenidoFicha(l) {
  const nombre = crear("h2", "", l.nombre);
  nombre.id = "ficha-nombre";
  const caja = crear("div", "ficha",
    crear("div", "cabeza",
      crear("div", "", nombre, crear("p", "datos", [l.empresa, l.email].filter(Boolean).join(", "))),
      boton("Cerrar ficha", "", () => $("ficha").close())),
    crear("section", "", crear("h3", "", "Su mensaje"), crear("p", "texto", l.mensaje)));

  if (l.puntuacion !== null) {
    const nota = crear("span", "categoria", `${CATEGORIA[l.categoria]}, ${l.puntuacion} de 100`);
    nota.dataset.valor = l.categoria;
    caja.append(crear("section", "",
      crear("h3", "", "Valoración"),
      crear("p", "", nota),
      crear("p", "texto", l.motivo),
      crear("p", "datos", `${ESTADO_LEAD[l.estado]}${l.crm_id ? `, ficha ${l.crm_id}` : ""}`),
      enlaceCrm(l)));
  }

  if (l.mensajes.length) {
    const correos = crear("section", "", crear("h3", "", "Correos"));
    l.mensajes.forEach((m) => correos.append(correo(l, m)));
    caja.append(correos);
  }

  const historial = crear("ul", "historial");
  l.tareas.forEach((t) => {
    const li = crear("li", "", crear("span", "que", `${nombres[t.agente] ?? t.agente}: ${t.titulo}`));
    if (t.error) li.append(crear("span", "error", t.error));
    if (t.estado === "fallida") {
      li.append(boton("Reintentar", "", (b) => hacer(b, () => pedir(`/tareas/${t.id}/reintentar`, { method: "POST" }), "Tarea devuelta a la cola")));
    } else {
      li.append(crear("span", "datos", describir(t).hora));
    }
    historial.append(li);
  });
  caja.append(crear("section", "", crear("h3", "", "Lo que han hecho los agentes"), historial));

  const listo = ["sincronizado", "en_seguimiento"].includes(l.estado);
  if (listo) {
    const botones = crear("div", "botones");
    if (l.mensajes.some((m) => m.enviado) && l.mensajes.every((m) => m.enviado)) {
      botones.append(boton("Preparar seguimiento", "", (b) => hacer(b, () => pedir(`/leads/${l.id}/seguimiento`, { method: "POST" }), "Seguimiento encargado")));
    }
    botones.append(boton("Dar por cerrado", "", (b) => hacer(b, () => pedir(`/leads/${l.id}/cerrar`, { method: "POST" }), "Lead cerrado")));
    caja.append(botones);
  }
  return caja;
}

function enlaceCrm(l) {
  if (!l.crm_enlace) return null;
  const a = crear("a", "", "Abrir en Odoo");
  a.href = l.crm_enlace;
  a.target = "_blank";
  a.rel = "noreferrer";
  return crear("p", "", a);
}

function correo(l, m) {
  const botones = crear("div", "botones");
  if (m.enviado) {
    botones.append(crear("span", "datos", `Enviado ${cuando(m.enviado)}`));
  } else {
    botones.append(
      boton("Copiar correo", "principal", async () => {
        try {
          await navigator.clipboard.writeText(`${m.asunto}\n\n${m.cuerpo}`);
          avisar("Correo copiado");
        } catch {
          avisar("El navegador no ha dejado copiar. Selecciona el texto a mano.");
        }
      }),
      boton("Marcar como enviado", "", (b) => hacer(b, () => pedir(`/mensajes/${m.id}/enviado`, { method: "POST" }), "Marcado como enviado")));
  }
  return crear("article", "correo", crear("p", "asunto", m.asunto), crear("p", "texto", m.cuerpo), botones);
}

// --- Arranque ---

function mostrarEntrada() {
  dentro = false;
  clearTimeout(reloj);
  if ($("ficha").open) $("ficha").close();
  $("panel").hidden = true;
  $("entrada").hidden = false;
  $("clave").focus();
}

let turno = 0;
async function refrescar() {
  clearTimeout(reloj);
  const mio = ++turno;
  try {
    const p = await pedir("/panel");
    if (mio !== turno) return;
    dentro = true;
    $("entrada").hidden = true;
    $("panel").hidden = false;
    pintar(p);
  } catch (e) {
    if (mio !== turno) return;
    if (e instanceof SinAcceso) return mostrarEntrada();
    $("panel").hidden = false;
    poner($("estado-ia"), "Sin conexión con el servidor. Reintentando...");
    $("estado-ia").classList.add("corte");
  }
  if (!document.hidden) reloj = setTimeout(refrescar, CADA);
}

function ponerLuz(luz) {
  document.documentElement.dataset.luz = luz;
  $("luz").textContent = luz === "noche" ? "Encender la luz" : "Apagar la luz";
  if (oficina) oficina.noche = luz === "noche";
}

const h = new Date().getHours();
ponerLuz(localStorage.getItem("luz") ?? (h >= 8 && h < 20 ? "dia" : "noche"));

$("luz").addEventListener("click", () => {
  const luz = document.documentElement.dataset.luz === "noche" ? "dia" : "noche";
  localStorage.setItem("luz", luz);
  ponerLuz(luz);
});
$("ejemplo").addEventListener("click", (e) => hacer(e.currentTarget, () => pedir("/leads/ejemplo", { method: "POST" })));
$("salir").addEventListener("click", (e) => hacer(e.currentTarget, () => pedir("/sesion", { method: "DELETE" })));
$("ficha").addEventListener("close", () => (leadAbierto = null));
$("form-clave").addEventListener("submit", async (e) => {
  e.preventDefault();
  $("error-clave").textContent = "";
  try {
    await pedir("/sesion", { method: "POST", body: JSON.stringify({ clave: $("clave").value }) });
    $("clave").value = "";
    await refrescar();
  } catch (error) {
    $("error-clave").textContent = error.message;
  }
});
document.addEventListener("visibilitychange", () => { if (!document.hidden && dentro) refrescar(); });
refrescar();
