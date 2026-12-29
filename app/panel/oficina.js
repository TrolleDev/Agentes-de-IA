// La oficina: dibuja las salas y mueve a los personajes. No pide datos; se los pasa app.js.

const ANCHO = 480, ALTO = 270, PASILLO = 152, VELOCIDAD = 70;
const quieto = matchMedia("(prefers-reduced-motion: reduce)");

// Cada sala: dónde está, de qué color es el suelo y dónde se trabaja.
const SALAS = {
  recepcion: { x: 8, y: 46, w: 110, h: 92, suelo: ["#c98f5a", "#bd8350"], rotulo: "Recepción" },
  analista: { x: 126, y: 46, w: 110, h: 92, suelo: ["#7fb3a8", "#76a99e"], rotulo: "Análisis", mesa: [181, 100] },
  redactor: { x: 244, y: 46, w: 110, h: 92, suelo: ["#d9a05b", "#cf954f"], rotulo: "Redacción", mesa: [299, 100] },
  archivera: { x: 362, y: 46, w: 110, h: 92, suelo: ["#9aa7c7", "#909dbd"], rotulo: "Archivo", mesa: [417, 100] },
  seguimiento: { x: 8, y: 168, w: 126, h: 94, suelo: ["#d98c7a", "#cf806e"], rotulo: "Seguimiento", mesa: [71, 224] },
  cafeteria: { x: 142, y: 168, w: 196, h: 94, suelo: ["#e9e2cf", "#cdd9c4"], rotulo: "Cafetería" },
  averias: { x: 346, y: 168, w: 126, h: 94, suelo: ["#8b949c", "#828b93"], rotulo: "Averías" },
};

const ASPECTO = {
  analista: { pelo: "#8a3b1e", piel: "#f3c9a4", ropa: "#2f7f73", pantalon: "#26384a", peinado: "largo", gafas: true },
  redactor: { pelo: "#2b2226", piel: "#a86f49", ropa: "#f0a92b", pantalon: "#4a3a5a", peinado: "corto", barba: true },
  archivera: { pelo: "#c9c4c0", piel: "#e9b48c", ropa: "#7a4d9c", pantalon: "#2c2c40", peinado: "mono" },
  seguimiento: { pelo: "#23405f", piel: "#f0c39a", ropa: "#c93f2b", pantalon: "#33475a", peinado: "gorra" },
};
const RELEVO = { pelo: "#5b4636", piel: "#d9a57e", ropa: "#5d7a3a", pantalon: "#2f3b3a", peinado: "corto" };

const CUERPO = [
  "...hhhhhh...",
  "..hhhhhhhh..",
  "..hhhhhhhh..",
  "..hssssssh..",
  "..ssessess..",
  "..ssssssss..",
  "...ssssss...",
  "..cccccccc..",
  ".cccccccccc.",
  ".cccccccccc.",
  ".sccccccccs.",
  "..pppppppp..",
];
const PIERNAS = [
  ["..ppp..ppp..", "..ppp..ppp..", "..bbb..bbb.."],
  ["..ppp..ppp..", "..bbb..ppp..", ".......bbb.."],
  ["..ppp..ppp..", "..ppp..bbb..", "..bbb......."],
];

const sprites = new Map();

function lienzo(w, h) {
  const c = document.createElement("canvas");
  c.width = w;
  c.height = h;
  return c;
}

function sprite(a, paso) {
  const clave = JSON.stringify(a) + paso;
  if (sprites.has(clave)) return sprites.get(clave);
  const color = { h: a.pelo, s: a.piel, e: "#1a1a22", c: a.ropa, p: a.pantalon, b: "#1d1a1a" };
  const dibujo = lienzo(14, 18), d = dibujo.getContext("2d");
  const punto = (x, y, w, h, c) => { d.fillStyle = c; d.fillRect(x + 1, y + 1, w, h); };
  [...CUERPO, ...PIERNAS[paso]].forEach((fila, y) =>
    [...fila].forEach((l, x) => l !== "." && punto(x, y, 1, 1, color[l])));
  if (a.peinado === "largo") { punto(1, 2, 2, 7, a.pelo); punto(9, 2, 2, 7, a.pelo); }
  if (a.peinado === "mono") punto(4, -1, 4, 2, a.pelo);
  if (a.peinado === "gorra") { punto(2, 0, 8, 3, a.pelo); punto(1, 3, 10, 1, "#f8fcfa"); }
  if (a.barba) { punto(3, 6, 6, 1, a.pelo); punto(2, 5, 1, 1, a.pelo); punto(9, 5, 1, 1, a.pelo); }
  if (a.gafas) { punto(3, 4, 2, 1, "#f8fcfa"); punto(7, 4, 2, 1, "#f8fcfa"); punto(5, 4, 2, 1, "#1a1a22"); punto(4, 4, 1, 1, "#1a1a22"); punto(7, 4, 1, 1, "#1a1a22"); }
  // Contorno oscuro, para que se distinga sobre cualquier suelo.
  const final = lienzo(16, 20), f = final.getContext("2d");
  for (const [x, y] of [[0, 1], [2, 1], [1, 0], [1, 2]]) f.drawImage(dibujo, x, y);
  f.globalCompositeOperation = "source-in";
  f.fillStyle = "#17201f";
  f.fillRect(0, 0, 16, 20);
  f.globalCompositeOperation = "source-over";
  f.drawImage(dibujo, 1, 1);
  sprites.set(clave, final);
  return final;
}

// --- Muebles. Se colocan por su base, para saber qué queda delante. ---

const caja = (g, x, y, w, h, c, borde = "#17201f") => {
  g.fillStyle = borde;
  g.fillRect(x, y, w, h);
  g.fillStyle = c;
  g.fillRect(x + 1, y + 1, w - 2, h - 2);
};
const trazo = (g, x, y, w, h, c) => { g.fillStyle = c; g.fillRect(x, y, w, h); };

function planta(g, x, y) {
  trazo(g, x + 3, y - 14, 4, 9, "#2f7a45");
  trazo(g, x, y - 12, 4, 5, "#3f9a58");
  trazo(g, x + 6, y - 13, 4, 6, "#3f9a58");
  trazo(g, x + 4, y - 16, 2, 4, "#59b872");
  caja(g, x + 1, y - 6, 8, 6, "#b5533c");
}

function mesa(g, x, y, tablero) {
  caja(g, x - 22, y, 44, 8, tablero);
  caja(g, x - 21, y + 7, 42, 11, "#5a3d2b");
  trazo(g, x - 1, y + 8, 1, 9, "#432b1d");
}

function ordenador(g, x, y, encendido, parpadeo) {
  caja(g, x - 8, y - 9, 16, 11, "#3c4650");
  trazo(g, x - 2, y + 2, 4, 2, "#17201f");
  if (encendido) trazo(g, x + 4, y - 1, 2, 1, parpadeo ? "#8df0b0" : "#2f7a45");
}

function estanteria(g, x, y, w) {
  caja(g, x, y - 30, w, 30, "#6b4632");
  const libros = ["#c93f2b", "#f0a92b", "#2f7f73", "#7a4d9c", "#f8fcfa", "#3f6fa8"];
  for (let fila = 0; fila < 3; fila++) {
    trazo(g, x + 2, y - 28 + fila * 9, w - 4, 8, "#3f281b");
    for (let i = 0; i * 3 < w - 7; i++) {
      const alto = 5 + ((i * 7 + fila * 3) % 3);
      trazo(g, x + 3 + i * 3, y - 20 + fila * 9 - alto, 2, alto, libros[(i * 5 + fila) % libros.length]);
    }
  }
}

function archivador(g, x, y, c) {
  caja(g, x, y - 28, 14, 28, c);
  for (let i = 0; i < 3; i++) {
    trazo(g, x + 2, y - 26 + i * 9, 10, 7, "#dbe3ee");
    trazo(g, x + 5, y - 23 + i * 9, 4, 1, "#17201f");
  }
}

function fondo() {
  const c = lienzo(ANCHO, ALTO), g = c.getContext("2d");
  // Pasillo de baldosas
  trazo(g, 0, 0, ANCHO, ALTO, "#51706c");
  for (let y = 40; y < ALTO; y += 10)
    for (let x = (y / 10) % 2 ? 0 : 10; x < ANCHO; x += 20) trazo(g, x, y, 10, 10, "#4b6965");
  // Pared del fondo
  trazo(g, 0, 0, ANCHO, 34, "#e8cf9f");
  trazo(g, 0, 26, ANCHO, 8, "#1e5a55");
  trazo(g, 0, 34, ANCHO, 3, "#17302f");

  for (const [clave, s] of Object.entries(SALAS)) {
    trazo(g, s.x - 2, s.y - 2, s.w + 4, s.h + 4, "#17302f");
    trazo(g, s.x, s.y, s.w, s.h, s.suelo[0]);
    if (clave === "cafeteria") {
      for (let y = 0; y < s.h; y += 8)
        for (let x = (y / 8) % 2 ? 0 : 8; x < s.w; x += 16)
          trazo(g, s.x + x, s.y + y, Math.min(8, s.w - x), Math.min(8, s.h - y), s.suelo[1]);
    } else {
      for (let y = 0; y < s.h; y += 6) {
        trazo(g, s.x, s.y + y, s.w, 1, s.suelo[1]);
        for (let x = (y * 5) % 34; x < s.w; x += 34) trazo(g, s.x + x, s.y + y, 1, Math.min(6, s.h - y), s.suelo[1]);
      }
    }
    // Hueco de la puerta que da al pasillo
    const centro = s.x + s.w / 2, puerta = s.y < PASILLO ? s.y + s.h : s.y - 2;
    trazo(g, centro - 40, puerta, 80, 2, s.suelo[1]);
  }

  // Recepción: mostrador, cordón de la cola y planta
  caja(g, 14, 62, 60, 9, "#f0a92b");
  caja(g, 15, 70, 58, 13, "#8a5a34");
  caja(g, 22, 55, 13, 9, "#f8fcfa");
  trazo(g, 24, 58, 8, 1, "#17201f");
  trazo(g, 24, 60, 6, 1, "#17201f");
  trazo(g, 16, 128, 94, 1, "#a8301f");
  for (let x = 16; x <= 110; x += 31) { caja(g, x - 1, 122, 4, 12, "#f0c94b"); }
  planta(g, 102, 72);
  // Análisis: pizarra con gráfico
  caja(g, 132, 50, 34, 24, "#f8fcfa");
  [[136, 6, "#2f7f73"], [142, 10, "#f0a92b"], [148, 8, "#c93f2b"], [154, 15, "#2f7f73"]]
    .forEach(([x, h, c]) => trazo(g, x, 71 - h, 4, h, c));
  planta(g, 222, 74);
  // Redacción: estantería de libros
  estanteria(g, 248, 82, 34);
  planta(g, 340, 74);
  // Archivo: archivadores
  [366, 381, 396].forEach((x, i) => archivador(g, x, 80, ["#5d6f99", "#7a4d9c", "#5d6f99"][i]));
  caja(g, 452, 62, 15, 18, "#c79a63");
  trazo(g, 458, 62, 3, 18, "#e8cf9f");
  // Seguimiento: calendario y sofá de espera
  caja(g, 14, 172, 24, 22, "#f8fcfa");
  trazo(g, 15, 173, 22, 5, "#c93f2b");
  for (let i = 0; i < 12; i++) trazo(g, 17 + (i % 4) * 5, 181 + Math.floor(i / 4) * 4, 3, 2, i === 6 ? "#c93f2b" : "#a5bfb8");
  planta(g, 118, 192);
  // Cafetería: barra, cafetera, mesas y sofá
  caja(g, 146, 172, 46, 9, "#f8fcfa");
  caja(g, 147, 180, 44, 11, "#2f7f73");
  caja(g, 150, 160, 14, 14, "#c93f2b");
  trazo(g, 153, 166, 8, 5, "#17201f");
  caja(g, 170, 166, 6, 7, "#e8cf9f");
  caja(g, 180, 166, 6, 7, "#8fd3c1");
  caja(g, 298, 226, 34, 9, "#3f8f80");
  caja(g, 296, 234, 38, 14, "#2f7f73");
  caja(g, 294, 230, 6, 18, "#256a60");
  caja(g, 330, 230, 6, 18, "#256a60");
  planta(g, 324, 192);
  // Averías: armario de servidores y caja de herramientas
  caja(g, 350, 172, 22, 40, "#26303a");
  for (let i = 0; i < 6; i++) trazo(g, 353, 175 + i * 6, 16, 4, "#3c4650");
  caja(g, 452, 184, 16, 9, "#c93f2b");
  trazo(g, 457, 182, 6, 2, "#17201f");
  for (let x = 349; x < 469; x += 12) { trazo(g, x, 257, 6, 4, "#f0c94b"); trazo(g, x + 6, 257, 6, 4, "#17201f"); }
  return c;
}

// Muebles que pueden quedar delante o detrás de alguien. `y` es la línea de su base.
function muebles(g, encendidos, t) {
  const parpadeo = Math.floor(t / 300) % 2 === 0;
  const lista = Object.entries(SALAS).filter(([, s]) => s.mesa).map(([clave, s]) => {
    const [x, y] = s.mesa;
    return {
      y: y + 6,
      pintar() {
        mesa(g, x, y, clave === "seguimiento" ? "#e8cf9f" : "#b98350");
        ordenador(g, x + 9, y, encendidos.has(clave), parpadeo);
        if (clave === "seguimiento") { caja(g, x - 17, y - 3, 11, 6, "#c93f2b"); trazo(g, x - 18, y - 5, 13, 2, "#17201f"); }
        else if (clave === "redactor") { caja(g, x - 17, y - 2, 11, 7, "#f8fcfa"); trazo(g, x - 15, y + 1, 7, 1, "#4a6562"); }
        else if (clave === "archivera") { caja(g, x - 17, y - 5, 12, 9, "#e8cf9f"); }
        else { caja(g, x - 14, y - 1, 6, 5, "#c93f2b"); }
      },
    };
  });
  for (const [x, y] of [[204, 236], [258, 212]])
    lista.push({ y: y + 6, pintar() { caja(g, x - 13, y - 2, 26, 9, "#f8fcfa"); trazo(g, x - 2, y + 7, 4, 6, "#17201f"); caja(g, x - 3, y - 4, 5, 5, "#f0a92b"); } });
  return lista;
}

const DESCANSO = [[176, 216], [226, 242], [284, 216], [170, 248], [276, 250], [236, 206]];

export class Oficina {
  constructor(tela, rotulos) {
    this.tela = tela;
    this.rotulos = rotulos;
    this.fondo = fondo();
    this.agentes = new Map();
    this.cola = [];
    this.fallos = [];
    this.noche = false;
    this.ultimo = performance.now();
    this.salas = {};
    for (const [clave, s] of Object.entries(SALAS)) {
      const e = this.rotulo("sala", s.rotulo);
      this.situar(e, s.x + s.w / 2, s.y - 1);
      this.salas[clave] = e;
    }
    new ResizeObserver(() => this.medir()).observe(tela);
    this.medir();
    requestAnimationFrame((t) => this.fotograma(t));
  }

  rotulo(clase, texto = "") {
    const e = document.createElement("div");
    e.className = clase;
    e.textContent = texto;
    this.rotulos.append(e);
    return e;
  }

  situar(e, x, y) {
    e.style.left = `${(x / ANCHO) * 100}%`;
    e.style.top = `${(y / ALTO) * 100}%`;
  }

  medir() {
    // Escala entera, para que todos los píxeles del dibujo salgan del mismo tamaño.
    this.escala = Math.max(1, Math.ceil((this.tela.clientWidth * devicePixelRatio) / ANCHO));
    this.tela.width = ANCHO * this.escala;
    this.tela.height = ALTO * this.escala;
    this.anchoCss = this.tela.clientWidth;
  }

  actualizar({ agentes, tareas, total_en_cola, total_fallidas }) {
    this.cola = tareas.filter((t) => t.estado === "en_cola").sort((a, b) => a.id - b.id);
    this.fallos = tareas.filter((t) => t.estado === "fallida");
    const contar = (clave, n) => {
      const texto = SALAS[clave].rotulo + (n ? ` (${n})` : "");
      if (this.salas[clave].textContent !== texto) this.salas[clave].textContent = texto;
    };
    contar("recepcion", total_en_cola);
    contar("averias", total_fallidas);

    agentes.forEach((datos, i) => {
      let a = this.agentes.get(datos.clave);
      if (!a) {
        const [x, y] = DESCANSO[i % DESCANSO.length];
        a = { ...datos, x, y, casa: [x, y], camino: [], destino: "casa", libreDesde: 0 };
        a.aspecto = ASPECTO[datos.clave] ?? RELEVO;
        a.etiqueta = this.rotulo("nombre", datos.nombre);
        a.bocadillo = this.rotulo("bocadillo");
        a.titulo = document.createElement("b");
        a.fase = document.createElement("span");
        const barra = document.createElement("span");
        barra.className = "barra";
        a.relleno = document.createElement("i");
        barra.append(a.relleno);
        a.bocadillo.append(a.titulo, a.fase, barra);
        this.agentes.set(datos.clave, a);
      }
      const suyas = tareas.filter((t) => t.agente === a.clave && t.estado === "en_curso").sort((p, q) => p.id - q.id);
      a.tarea = suyas[0];
      a.bocadillo.hidden = !a.tarea;
      if (a.tarea) {
        a.libreDesde = performance.now();
        a.titulo.textContent = a.tarea.titulo;
        a.fase.textContent = `${a.tarea.fase || "Empezando"} ${a.tarea.progreso} %` + (suyas.length > 1 ? ` (+${suyas.length - 1})` : "");
        a.relleno.style.width = `${a.tarea.progreso}%`;
        this.enviar(a, "mesa");
      }
    });
    const ocupados = [...this.agentes.values()].filter((a) => a.tarea).map((a) => `${a.nombre}: ${a.tarea.titulo}, ${a.tarea.fase}`);
    this.tela.setAttribute("aria-label", ocupados.length ? `Trabajando ahora: ${ocupados.join("; ")}` : "Todos los agentes están en la cafetería, sin tareas");
  }

  enviar(a, destino) {
    if (a.destino === destino) return;
    a.destino = destino;
    const sala = SALAS[a.clave];
    // Un agente nuevo que aún no tiene sala trabaja desde la cafetería.
    if (!sala?.mesa) return;
    const [mx, my] = sala.mesa, [cx, cy] = a.casa, arriba = my < PASILLO;
    // En las salas de arriba se rodea la mesa para no atravesarla.
    const vuelta = arriba ? [[mx - 32, PASILLO], [mx - 32, my]] : [[mx, PASILLO]];
    const ida = [[cx, PASILLO], ...vuelta, [mx, my]];
    a.camino = destino === "mesa" ? ida : [...vuelta.reverse(), [cx, PASILLO], [cx, cy]];
    if (quieto.matches) { [a.x, a.y] = a.camino.at(-1); a.camino = []; }
  }

  mover(a, dt) {
    let queda = VELOCIDAD * dt;
    while (queda > 0 && a.camino.length) {
      const [x, y] = a.camino[0], d = Math.hypot(x - a.x, y - a.y);
      if (d <= queda) { a.x = x; a.y = y; a.camino.shift(); queda -= d; }
      else { a.x += ((x - a.x) / d) * queda; a.y += ((y - a.y) / d) * queda; queda = 0; }
    }
  }

  fotograma(t) {
    requestAnimationFrame((s) => this.fotograma(s));
    if (!this.tela.clientWidth) return;
    const dt = Math.min(0.1, (t - this.ultimo) / 1000);
    this.ultimo = t;
    const g = this.tela.getContext("2d");
    g.setTransform(this.escala, 0, 0, this.escala, 0, 0);
    g.imageSmoothingEnabled = false;
    g.drawImage(this.fondo, 0, 0);
    this.ventanas(g);

    const reloj = quieto.matches ? 0 : t;
    const encendidos = new Set();
    const cosas = [];
    for (const a of this.agentes.values()) {
      if (!a.tarea && a.destino === "mesa" && t - a.libreDesde > 2500) this.enviar(a, "casa");
      this.mover(a, dt);
      const andando = a.camino.length > 0;
      if (a.tarea && !andando) encendidos.add(a.clave);
      const paso = andando ? 1 + (Math.floor(t / 140) % 2) : 0;
      const bote = a.tarea && !andando ? Math.floor(reloj / 220) % 2 : 0;
      cosas.push({ y: a.y, pintar: () => this.persona(g, a.aspecto, a.x, a.y - bote, paso) });
      this.situar(a.etiqueta, a.x, a.y + (a.destino === "mesa" && !andando ? 19 : 2));
      this.situarBocadillo(a);
    }
    this.cola.slice(0, 6).forEach((tarea, i) =>
      cosas.push({ y: 120, pintar: () => this.persona(g, visitante(tarea.lead_id ?? tarea.id), 24 + i * 15, 120, 0) }));
    this.fallos.slice(0, 5).forEach((tarea, i) =>
      cosas.push({ y: 246, pintar: () => {
        const x = 386 + i * 18;
        this.persona(g, visitante(tarea.lead_id ?? tarea.id), x, 246, 0);
        caja(g, x - 4, 214 - (Math.floor(reloj / 400) % 2), 8, 11, "#f8fcfa");
        trazo(g, x - 1, 216 - (Math.floor(reloj / 400) % 2), 2, 4, "#c93f2b");
        trazo(g, x - 1, 221 - (Math.floor(reloj / 400) % 2), 2, 2, "#c93f2b");
      } }));
    cosas.push(...muebles(g, encendidos, reloj));
    cosas.sort((a, b) => a.y - b.y).forEach((c) => c.pintar());

    // Luces del armario de servidores: rojas si algo ha fallado.
    for (let i = 0; i < 6; i++) {
      const viva = (Math.floor(reloj / 500) + i) % 3 !== 0;
      trazo(g, 365, 176 + i * 6, 2, 2, this.fallos.length ? (viva ? "#ff6a50" : "#6b2a20") : viva ? "#7ef0a5" : "#2f7a45");
    }
    if (this.noche) this.oscurecer(g, encendidos);
  }

  ventanas(g) {
    const cielo = this.noche ? "#132a4a" : "#a9dcf0";
    for (const x of [30, 100, 170, 280, 350, 420]) {
      caja(g, x, 5, 30, 18, cielo, "#6b4632");
      if (this.noche) { trazo(g, x + 6, 9, 1, 1, "#f8fcfa"); trazo(g, x + 20, 13, 1, 1, "#f8fcfa"); trazo(g, x + 24, 8, 1, 1, "#f8fcfa"); }
      else { trazo(g, x + 5, 12, 9, 3, "#f8fcfa"); trazo(g, x + 18, 9, 7, 2, "#f8fcfa"); }
      trazo(g, x + 14, 5, 2, 18, "#6b4632");
    }
    // Reloj de pared con la hora real
    const ahora = new Date();
    caja(g, 230, 4, 20, 20, "#f8fcfa", "#6b4632");
    g.strokeStyle = "#17201f";
    g.lineWidth = 1;
    for (const [vuelta, largo] of [[(ahora.getHours() + ahora.getMinutes() / 60) / 12, 4], [ahora.getMinutes() / 60, 7]]) {
      g.beginPath();
      g.moveTo(240, 14);
      g.lineTo(240 + Math.sin(vuelta * 2 * Math.PI) * largo, 14 - Math.cos(vuelta * 2 * Math.PI) * largo);
      g.stroke();
    }
  }

  oscurecer(g, encendidos) {
    g.fillStyle = "rgba(10, 22, 58, .48)";
    g.fillRect(0, 0, ANCHO, ALTO);
    g.globalCompositeOperation = "overlay";
    const lamparas = [[240, 212, 90], [60, 80, 50]];
    for (const clave of encendidos) lamparas.push([...SALAS[clave].mesa, 58]);
    for (const [x, y, r] of lamparas) {
      const luz = g.createRadialGradient(x, y, 4, x, y, r);
      luz.addColorStop(0, "rgba(255, 214, 130, .85)");
      luz.addColorStop(1, "rgba(255, 214, 130, 0)");
      g.fillStyle = luz;
      g.fillRect(x - r, y - r, r * 2, r * 2);
    }
    g.globalCompositeOperation = "source-over";
  }

  persona(g, aspecto, x, y, paso) {
    g.fillStyle = "rgba(15, 25, 25, .28)";
    g.fillRect(Math.round(x) - 6, Math.round(y) - 1, 12, 3);
    g.drawImage(sprite(aspecto, paso), Math.round(x) - 8, Math.round(y) - 18);
  }

  situarBocadillo(a) {
    if (a.bocadillo.hidden) return;
    const medio = a.bocadillo.offsetWidth / 2, x = (a.x / ANCHO) * this.anchoCss;
    const dentro = Math.max(medio + 4, Math.min(this.anchoCss - medio - 4, x));
    a.bocadillo.style.left = `${dentro}px`;
    a.bocadillo.style.top = `${((a.y - 21) / ALTO) * 100}%`;
    a.bocadillo.style.transform = "translate(-50%, -100%)";
  }
}

function visitante(n) {
  const elegir = (lista, salto) => lista[(n * salto) % lista.length];
  return {
    pelo: elegir(["#3b2a20", "#b8742f", "#1f1f28", "#8d8f96", "#6e2f1c"], 3),
    piel: elegir(["#f3c9a4", "#a86f49", "#e0aa80", "#7b4c31"], 1),
    ropa: elegir(["#3f6fa8", "#5d8a4a", "#b0567c", "#d0803a", "#5f6c78", "#4a9aa5"], 5),
    pantalon: elegir(["#2c3440", "#51483a", "#3a3150"], 1),
    peinado: elegir(["corto", "largo", "mono"], 2),
  };
}
