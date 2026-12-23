// Utilidades comunes de las pantallas de la fase 2. Todo texto que viene de la API o de una oferta
// se pinta con textContent (helper nodo): nunca como HTML.
const $ = (id) => document.getElementById(id);
let csrf = null;

// El menú (RF-21.10): cinco destinos, con su dibujo.
const PESTANAS = [
  ["Ofertas", "/ofertas", "lupa"],
  ["Candidaturas", "/candidaturas", "avion"],
  ["Entrevista", "/entrevista", "bocadillo"],
  ["Perfil", "/perfil", "persona"],
  ["Cuenta", "/cuenta", "ajustes"],
];

const DIBUJOS = {
  lupa: ["M11 19a8 8 0 1 0 0-16 8 8 0 0 0 0 16z", "M21 21l-4.3-4.3"],
  avion: ["M22 2L11 13", "M22 2l-7 20-4-9-9-4z"],
  bocadillo: ["M21 12a8 8 0 0 1-8 8H4l2-3a8 8 0 1 1 15-5z"],
  persona: ["M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8z", "M4 21a8 8 0 0 1 16 0"],
  ajustes: ["M4 6h10", "M18 6h2", "M16 4v4", "M4 12h2", "M10 12h10", "M8 10v4", "M4 18h12", "M20 18h0",
            "M18 16v4"],
};

// Dibujo del menú (SVG con DOM, sin HTML): adorna; el nombre del destino va al lado.
function icono(nombre) {
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  for (const [k, v] of Object.entries({ viewBox: "0 0 24 24", width: "22", height: "22", fill: "none",
    stroke: "currentColor", "stroke-width": "2", "stroke-linecap": "round", "stroke-linejoin": "round",
    "aria-hidden": "true" })) svg.setAttribute(k, v);
  for (const d of DIBUJOS[nombre]) {
    const p = document.createElementNS(ns, "path");
    p.setAttribute("d", d);
    svg.append(p);
  }
  return svg;
}

function nodo(etiqueta, texto, clase) {
  const el = document.createElement(etiqueta);
  if (texto !== undefined && texto !== null) el.textContent = texto;
  if (clase) el.className = clase;
  return el;
}

// Buscador de texto (spec 013, T25): sin mayúsculas ni tildes; deben aparecer todas las palabras, en cualquier campo.
function coincideBusqueda(consulta, campos) {
  const limpio = (t) => String(t ?? "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
  const palabras = limpio(consulta).split(/\s+/).filter(Boolean);
  const texto = campos.map(limpio).join(" ");
  return palabras.every((p) => texto.includes(p)) && (palabras.length === 0 || texto.trim() !== "");
}

function campo(etiqueta, control) {
  const l = nodo("label");
  l.append(nodo("span", etiqueta), control);
  return l;
}

// Selector del diseño del PDF y de su color de acento (RF-13.26 y RF-13.26b): lo ofrece el servidor y recuerda lo
// último. `alCambiar(clave)` se llama al cargar y cada vez que ella cambia algo; la clave es «n:color»
// (p. ej. «2:granate»). `valor()` la da.
function selectorDiseno(alCambiar) {
  const caja = nodo("div", null, "selector-diseno");
  const sel = nodo("select");
  const selColor = nodo("select");
  const muestra = nodo("span", null, "muestra-color");
  muestra.setAttribute("aria-hidden", "true");
  const describe = nodo("p", null, "suave");
  const fila = nodo("div", null, "selector-diseno-fila");
  fila.append(campo("Diseño del PDF", sel), campo("Color de acento", selColor), muestra);
  caja.append(fila, describe);
  const estado = { clave: null, valor: () => estado.clave, caja };
  let lista = [];
  const actual = () => lista.find((d) => d.clave === sel.value) || { colores: [] };
  const llenarColores = (color) => {
    selColor.replaceChildren();
    for (const c of actual().colores) { const o = nodo("option", c.nombre); o.value = c.id; selColor.append(o); }
    selColor.value = color || actual().color;
  };
  const ver = () => {
    estado.clave = `${sel.value}:${selColor.value}`;
    describe.textContent = actual().describe || "";
    muestra.style.background = (actual().colores.find((c) => c.id === selColor.value) || {}).hex || "";
    alCambiar?.(estado.clave);
  };
  api("/api/perfil/disenos").then((r) => {
    if (!r.ok) { caja.hidden = true; return; }
    lista = r.datos.disenos;
    for (const d of lista) { const o = nodo("option", `${d.clave} · ${d.titulo}`); o.value = d.clave; sel.append(o); }
    const [numero, color] = r.datos.actual.split(":");
    sel.value = numero;
    llenarColores(color);
    ver();
  });
  const guardar = () => { ver(); api("/api/perfil/diseno", { metodo: "PUT", cuerpo: { diseno: estado.clave } }); };
  sel.addEventListener("change", () => { llenarColores(); guardar(); });   // cada diseño, con su paleta
  selColor.addEventListener("change", guardar);
  return estado;
}

// Icono de papelera (SVG con DOM, sin HTML): el botón que lo lleva debe tener aria-label.
function iconoPapelera() {
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  for (const [k, v] of Object.entries({ viewBox: "0 0 24 24", width: "18", height: "18", fill: "none",
    stroke: "currentColor", "stroke-width": "2", "stroke-linecap": "round", "stroke-linejoin": "round",
    "aria-hidden": "true" })) svg.setAttribute(k, v);
  for (const d of ["M3 6h18", "M8 6V4h8v2", "M6 6l1 14h10l1-14", "M10 11v6", "M14 11v6"]) {
    const p = document.createElementNS(ns, "path");
    p.setAttribute("d", d);
    svg.append(p);
  }
  return svg;
}

// Llama a la API con CSRF si cambia algo. Devuelve { ok, estado, datos, motivo }.
async function api(ruta, { metodo = "GET", cuerpo, formulario } = {}) {
  const cabeceras = {};
  if (metodo !== "GET") cabeceras["X-CSRF-Token"] = csrf;
  let body;
  if (formulario) body = formulario;
  else if (cuerpo !== undefined) {
    cabeceras["Content-Type"] = "application/json";
    body = JSON.stringify(cuerpo);
  }
  let r;
  try {
    r = await fetch(ruta, { method: metodo, headers: cabeceras, body });
  } catch (e) {
    return { ok: false, estado: 0, datos: null, motivo: "No hay conexión con Horma." };
  }
  let datos = null;
  try {
    datos = await r.json();
  } catch (e) {
    datos = null;
  }
  let motivo = null;
  if (!r.ok) {
    const d = datos && datos.detail;
    if (typeof d === "string") motivo = d;
    else if (Array.isArray(d) && d.length) {   // validación de FastAPI: lista de {loc, msg}
      motivo = "Revisa los datos: " + d.slice(0, 3).map((x) => {
        const donde = Array.isArray(x.loc) ? x.loc.filter((l) => l !== "body").join(" › ") : "";
        return donde ? `${donde}: ${x.msg}` : x.msg;
      }).join("; ");
    } else motivo = `No se pudo completar la acción (error ${r.status}).`;
  }
  return { ok: r.ok, estado: r.status, datos, motivo };
}

function avisar(texto, esError) {
  const a = $("aviso");
  if (!a) return;
  a.className = esError ? "error" : "";
  a.setAttribute("role", esError ? "alert" : "status");
  a.textContent = texto || "";
  if (esError && texto) a.scrollIntoView({ block: "nearest", behavior: "smooth" });
}

// Cabecera común (RF-21.10 a 21.15): la marca, el menú y, aparte, el tema (y «Admin»). Sin sesión, a la portada.
async function arrancar(activa) {
  const r = await fetch("/api/yo");
  if (!r.ok) {
    location.href = "/";
    return null;
  }
  const yo = await r.json();
  csrf = yo.csrf;
  if (yo.politica_pendiente || yo.condiciones_pendientes) {   // RF-15.22 y 19.22: lo nuevo, antes de seguir
    location.href = "/politica-nueva";
    return null;
  }
  const marca = document.querySelector(".cabecera .marca");   // RF-10.1d: la marca lleva a Ofertas
  if (marca) marca.href = "/ofertas";
  const nav = $("pestanas");
  for (const [etiqueta, ruta, dibujo] of PESTANAS) {
    const activaAhora = ruta === activa;
    const a = nodo("a", null, activaAhora ? "pestana activa" : "pestana");
    a.href = ruta;
    a.append(icono(dibujo), nodo("span", etiqueta, "nombre"));
    if (ruta === "/candidaturas" && yo.te_toca) {   // RF-21.15: el número se ve y se lee
      const n = nodo("span", String(yo.te_toca), "cuenta");
      n.append(nodo("span", " te toca a ti", "solo-lector"));
      a.append(n);
    }
    if (activaAhora) a.setAttribute("aria-current", "page");
    nav.append(a);
  }
  const pie = nodo("div", null, "menu-pie");
  if (yo.admin) {   // RF-7.7: «Admin» solo para administradoras, fuera de los cinco destinos
    const admin = nodo("a", "Admin", "pestana");
    admin.href = "/ingesta";
    pie.append(admin);
  }
  const tema = nodo("button", null, "secundario tema");
  tema.type = "button";
  vincularTema(tema);
  pie.append(tema);
  $("cabecera").append(pie);
  return yo;
}

// En el móvil, un botón con más de 14 caracteres ocupa su fila entera (RF-20.5, 10), y también el corto que se
// queda sin pareja: se marcan con «largo».
function marcarLargos(raiz) {
  for (const fila of raiz.querySelectorAll(".fila")) {
    let cortos = [];
    const cerrar = () => {
      if (cortos.length % 2) cortos[cortos.length - 1].classList.add("largo");
      cortos = [];
    };
    for (const b of fila.children) {
      if (b.hidden || !b.matches("button:not(.icono):not(.boton-icono), .boton")) { cerrar(); continue; }
      const largo = b.textContent.trim().length > 14;
      b.classList.toggle("largo", largo);
      if (largo) cerrar(); else cortos.push(b);
    }
    cerrar();
  }
}
if (typeof MutationObserver !== "undefined" && typeof document !== "undefined" && document.body) {
  marcarLargos(document.body);
  new MutationObserver(() => marcarLargos(document.body)).observe(document.body,
    { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ["hidden"] });
}

// Cabecera de las pantallas de Admin (RF-6.3d): solo comprueba la sesión y enlaza «Salir». Sin sesión, a la landing.
async function arrancarAdmin() {
  const r = await fetch("/api/yo");
  if (!r.ok) {
    location.href = "/";
    return null;
  }
  const yo = await r.json();
  csrf = yo.csrf;
  $("salir").addEventListener("click", async () => {
    await fetch("/auth/logout", { method: "POST", headers: { "X-CSRF-Token": csrf } });
    location.href = "/";
  });
  return yo;
}

// `GET /api/perfil`, una sola vez por pantalla (RF-10.22): cada pantalla la pide una vez.
let perfilDeLaPantalla = null;
function pedirPerfil() {
  perfilDeLaPantalla = perfilDeLaPantalla || api("/api/perfil");
  return perfilDeLaPantalla;
}

// Barra de avance (RF-8.7): frase con el porcentaje y pista con `role="progressbar"`. Devuelve `poner(%)`,
// `quitar()`, `vincular(clave)` y `caja` (para volver a colocarla sin perder su avance al repintar la pantalla).
// El servidor avanza por pasos y el más largo suele ser una sola llamada al modelo (un CV: 0 % casi todo el rato).
// Entre pasos la barra avanza sola según lo que suele tardar esa tarea (`duracion`, en segundos): rápida al principio
// y cada vez más despacio, acercándose a AVANCE_TECHO sin llegar (a su duración típica va por el 60 %). Un paso real
// la adelanta si va por detrás; nunca baja ni llega al 100 % antes de terminar. Si el % no cambia en 3 s, la caja
// lleva la clase `esperando` (el relleno late). `vincular` guarda en `sessionStorage` el valor y la hora de cada
// tarea: al volver de otra pestaña la barra retoma su punto y cuenta también el tiempo que estuvo fuera (RF-10.8c,
// D-035). `quitar` borra la clave: la tarea ya terminó. Sin animación (movimiento reducido), solo pasos reales.
const AVANCE_TICK_MS = 400;
const AVANCE_TECHO = 95;
const AVANCE_QUIETO_MS = 3000;   // sin cambiar el % este rato, el relleno late
// Lo que suele tardar cada tarea, en segundos: medianas de las tareas hechas en la BD local (25-nov, 5 días).
// «oferta» es leer la página (8 s) y analizarla (46 s); «compatibilidad», una tanda de `recomendar`.
const DURACION_TIPICA_S = { perfil: 37, oferta: 55, candidatura: 106, compatibilidad: 15 };

function leerAvance(clave) {
  const s = sessionStorage.getItem(clave);
  if (s === null) return null;
  try {
    const g = JSON.parse(s);
    if (typeof g === "number") return { v: g, t: 0 };   // guardado por la versión anterior: sin hora
    return g && typeof g.v === "number" ? g : null;
  } catch (e) {
    return null;
  }
}

function barraAvance(contenedor, texto, indeterminada = false, duracion = 40) {
  const caja = nodo("div", null, "barra-avance");
  const frase = nodo("span", null, "texto");
  const pista = nodo("div", null, "pista");
  pista.setAttribute("role", "progressbar");
  pista.setAttribute("aria-label", texto);
  pista.setAttribute("aria-valuemin", "0");
  pista.setAttribute("aria-valuemax", "100");
  const relleno = nodo("span", null, "relleno");
  pista.append(relleno);
  caja.append(frase, pista);
  contenedor.append(caja);
  const tau = Math.max(1, Number(duracion) || 40) * 1000;
  // dónde va la barra `ms` milisegundos después de estar en `desde`, sin pasos reales entre medias
  const acercar = (desde, ms) => (desde >= AVANCE_TECHO ? desde : AVANCE_TECHO - (AVANCE_TECHO - desde) * Math.exp(-ms / tau));
  let real = 0;
  let mostrado = 0;
  let reloj = null;
  let clave = null;
  let anima = false;
  let ultimo = -1;
  let quietos = 0;   // ticks seguidos sin cambiar el %
  const pintar = () => {
    const v = Math.max(0, Math.min(100, Math.round(mostrado)));
    if (v !== ultimo) {
      ultimo = v;
      quietos = 0;
    }
    frase.textContent = `${texto} · ${v} %`;
    pista.setAttribute("aria-valuenow", String(v));
    relleno.style.width = `${mostrado}%`;   // por CSSOM: la CSP no permite style= en el HTML
    if (clave) sessionStorage.setItem(clave, JSON.stringify({ v: mostrado, t: Date.now() }));
    caja.classList.toggle("esperando", anima && real < 100 && quietos * AVANCE_TICK_MS >= AVANCE_QUIETO_MS);
  };
  const vincular = (nueva) => {
    if (indeterminada || clave === nueva) return;
    clave = nueva;
    const g = leerAvance(clave);
    if (g && g.v < 100) {
      // el rato en otra pestaña cuenta como si hubiera seguido aquí; sin animación no se inventa avance
      const fuera = anima && g.t ? Math.max(0, Date.now() - g.t) : 0;
      mostrado = Math.max(mostrado, acercar(g.v, fuera));
    }
    pintar();
  };
  const quitar = () => {
    if (clave) sessionStorage.removeItem(clave);
    clave = null;
    clearInterval(reloj);
    caja.remove();
  };
  const avanzarSolo = () => {
    if (!caja.isConnected) return;   // la pantalla se está repintando: se retoma al volver a colocarla
    if (real >= 100) return;
    mostrado = acercar(mostrado, AVANCE_TICK_MS);
    quietos += 1;
    pintar();
  };
  const poner = (p) => {
    real = Math.max(real, Math.max(0, Math.min(100, Number(p) || 0)));   // nunca baja
    mostrado = real >= 100 ? 100 : Math.max(mostrado, real);
    pintar();
  };
  if (indeterminada) {   // sin porcentaje: Horma trabaja y aún no sabe cuánto falta
    caja.classList.add("indeterminada");
    pista.removeAttribute("aria-valuenow");
    pista.setAttribute("aria-busy", "true");
    frase.textContent = `${texto}…`;
  } else {
    // un mínimo visible: la barra lima se ve desde el primer momento, no una pista vacía
    mostrado = 2;
    poner(0);
    if (!window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      anima = true;
      reloj = setInterval(avanzarSolo, AVANCE_TICK_MS);
      pintar();
    }
  }
  return { poner, quitar, vincular, caja };
}

// Sigue una tarea del servidor cada 3 s mientras esté en marcha, sin límite (RF-8.7f). `alAvanzar(progreso, tarea)`
// en cada consulta; `alTerminar(tarea)` al acabar (estado «hecha» o «error»). Devuelve una función para dejar de seguirla.
const SONDEO_TAREA_MS = 3000;
function seguirTarea(id, alAvanzar, alTerminar) {
  let parar = false;
  async function sondear() {
    if (parar) return;
    const r = await api(`/api/tareas/${id}`);
    if (parar) return;
    if (r.estado === 0) return setTimeout(sondear, SONDEO_TAREA_MS);   // sin conexión: se vuelve a intentar
    if (!r.ok) return alTerminar({ id, estado: "error", progreso: 0, motivo: r.motivo });
    const t = r.datos;
    if (alAvanzar) alAvanzar(t.progreso, t);
    if (t.estado === "pendiente" || t.estado === "en_curso") return setTimeout(sondear, SONDEO_TAREA_MS);
    alTerminar(t);
  }
  sondear();
  return () => { parar = true; };
}

// «Ver oferta original» (RF-8.3): ventana con el texto tal como entró. Todo va con textContent y el texto
// conserva sus saltos de línea con CSS; un enlace o una instrucción dentro del texto no se activa.
function urlSegura(u) {
  return typeof u === "string" && /^https?:\/\//i.test(u);
}

function ventanaOriginal() {
  let v = $("ventana-original");
  if (v) return v;
  v = nodo("dialog", null, "ventana");
  v.id = "ventana-original";
  v.setAttribute("aria-labelledby", "original-titulo");
  const cerrar = nodo("button", "Cerrar", "secundario");
  cerrar.type = "button";
  cerrar.id = "original-cerrar";
  cerrar.addEventListener("click", () => v.close());
  const cab = nodo("header");
  cab.append(nodo("h3", null, "titulo-oferta"), cerrar);
  cab.firstChild.id = "original-titulo";
  const cuerpo = nodo("div", null, "ventana-cuerpo");
  cuerpo.id = "original-cuerpo";
  v.append(cab, cuerpo);
  document.body.append(v);
  return v;
}

// Marca de las ofertas propias cuya dirección no es de ninguna fuente del banco de Horma (o que no tienen).
function textoFuenteDesconocida(o) {
  return o.url ? TEXTOS.fuenteDesconocida : TEXTOS.sinFuente;
}

// Da formato legible al texto de una oferta sin tocar su contenido: apartados en negrita, listas y párrafos.
// Todo con textContent (nunca HTML): un <script> o un enlace pegado solo se ve como texto.
function esTituloDeApartado(l) {
  if (l.length > 60 || /[.;,]$/.test(l)) return false;
  if (/:$/.test(l)) return true;
  const letras = l.replace(/[^A-Za-zÁÉÍÓÚÜÑáéíóúüñ]/g, "");
  return letras.length > 3 && letras === letras.toUpperCase();
}

function textoBonito(texto) {
  const hoja = nodo("article", null, "texto-original");
  let lista = null;
  let parrafo = [];
  const cerrarParrafo = () => {
    if (parrafo.length >= 3 && parrafo.every((l) => l.length <= 160)) {   // varias líneas cortas seguidas: una lista
      const ul = nodo("ul", null, "lista-original");
      ul.append(...parrafo.map((l) => nodo("li", l)));
      hoja.append(ul);
    } else if (parrafo.length) {
      hoja.append(nodo("p", parrafo.join(" ")));
    }
    parrafo = [];
  };
  const lineas = String(texto || "").split(/\r?\n/);
  lineas.forEach((crudo, i) => {
    const l = crudo.trim();
    if (!l) { cerrarParrafo(); lista = null; return; }
    const v = l.match(/^(?:[-*+•·–]|\d+[.)])\s+(.*)$/);
    if (v) {
      cerrarParrafo();
      if (!lista) { lista = nodo("ul", null, "lista-original"); hoja.append(lista); }
      lista.append(nodo("li", v[1]));
      return;
    }
    lista = null;
    const sola = (i === 0 || !(lineas[i - 1] || "").trim()) && !(lineas[i + 1] || "").trim();
    if (esTituloDeApartado(l) || (sola && l.length <= 50 && !/[.!?]$/.test(l))) {
      cerrarParrafo();
      hoja.append(nodo("h4", l.replace(/:$/, ""), "apartado-original"));
      return;
    }
    parrafo.push(l);
  });
  cerrarParrafo();
  return hoja;
}

async function verOriginal(id) {
  const disparador = document.activeElement;
  const r = await api(`/api/ofertas/${id}/original`);
  if (!r.ok) return avisar(r.motivo, true);
  const o = r.datos;
  const v = ventanaOriginal();
  $("original-titulo").textContent = o.titulo || "Oferta sin título";
  const origen = o.propia ? TEXTOS.anadidaPorTi : (o.atribucion || o.fuente || "Catálogo de Horma");
  const cuerpo = $("original-cuerpo");
  cuerpo.replaceChildren(
    nodo("p", [o.empresa || "Empresa sin indicar", origen].join(" · "), "suave"),
    nodo("p", o.fecha_publicacion ? `Publicada el ${fecha(o.fecha_publicacion)}` : "No consta fecha de publicación", "suave"),
  );
  if (urlSegura(o.url)) {
    const a = nodo("a", "Abrir en la web de origen");
    a.href = o.url;
    a.target = "_blank";
    a.rel = "noopener noreferrer";
    cuerpo.append(a);
  }
  if (o.sin_copiar) {
    cuerpo.append(nodo("p", TEXTOS.leelaEnLaWeb(o.empresa), "alerta"));
  } else {
    if (o.sin_texto_completo) cuerpo.append(nodo("p", TEXTOS.extractoExplicado, "alerta"));
    cuerpo.append(textoBonito(o.texto));
  }
  v.addEventListener("close", () => { if (disparador && disparador.isConnected) disparador.focus(); }, { once: true });
  v.showModal();
}

// Dibuja el Markdown del CV como un documento (sin HTML pegado: todo va con textContent).
function cvBonito(md) {
  const hoja = nodo("article", null, "cv-hoja");
  let lista = null;
  const lineas = md.split("\n");
  let primero = true;
  for (const crudo of lineas) {
    const linea = crudo.trim();
    if (!linea) { lista = null; continue; }
    const t = linea.match(/^(#{1,6})\s+(.*)$/);
    if (t) {
      lista = null;
      hoja.append(nodo(primero ? "h4" : "h5", t[2].replace(/[*_`]/g, ""), primero ? "cv-nombre" : "cv-seccion"));
      primero = false;
      continue;
    }
    primero = false;
    const v = linea.match(/^(?:[-*+•]|\d+[.)])\s+(.*)$/);
    if (v) {
      if (!lista) { lista = nodo("ul", null, "cv-lista"); hoja.append(lista); }
      lista.append(nodo("li", v[1].replace(/[*_`]/g, "")));
      continue;
    }
    lista = null;
    const partes = linea.replace(/[*_`]/g, "").split(/\s[·|]\s/);
    const p = nodo("p", null, "cv-linea");
    p.append(nodo("strong", partes[0]));
    if (partes.length > 1) p.append(nodo("span", partes.slice(1).join(" · "), "cv-detalle"));
    hoja.append(p);
  }
  return hoja;
}

// La carta se ve como carta (RF-10.4d): párrafos, sin negritas ni secciones. Cada línea con texto es un párrafo.
function cartaBonita(md) {
  const hoja = nodo("article", null, "cv-hoja carta-hoja");
  for (const crudo of md.split("\n")) {
    const linea = crudo.trim().replace(/^(?:#{1,6}|[-*+•])\s+/, "").replace(/[*_`]/g, "");
    if (linea) hoja.append(nodo("p", linea, "cv-linea"));
  }
  return hoja;
}

// --- Explicación plegable: ayuda «?» con globo propio, clic o foco, Escape y clic fuera (RF-6.7b, RF-10.14m) ---
function cerrarAyudas(salvo = null) {
  for (const b of document.querySelectorAll("button.ayuda[aria-expanded='true']")) {
    if (b === salvo) continue;
    b.setAttribute("aria-expanded", "false");
    document.getElementById(b.getAttribute("aria-describedby")).hidden = true;
  }
}
document.addEventListener("click", (e) => cerrarAyudas(e.target.closest("button.ayuda")));
document.addEventListener("keydown", (e) => {
  if (e.key !== "Escape") return;
  const abierta = document.querySelector("button.ayuda[aria-expanded='true']");
  cerrarAyudas();
  if (abierta) abierta.focus();
});

function ayuda(nombre, texto, i) {
  const q = nodo("button", "?", "ayuda");
  q.type = "button";
  q.setAttribute("aria-label", `Qué significa «${nombre}»`);
  q.setAttribute("aria-expanded", "false");
  const globo = nodo("span", texto, "ayuda-globo");
  globo.id = `ayuda-${i}`;
  globo.hidden = true;
  q.setAttribute("aria-describedby", globo.id);
  q.addEventListener("click", () => {
    const abrir = globo.hidden;
    globo.hidden = !abrir;
    q.setAttribute("aria-expanded", String(abrir));
  });
  q.addEventListener("focusout", (e) => {
    if (!globo.contains(e.relatedTarget)) {
      globo.hidden = true;
      q.setAttribute("aria-expanded", "false");
    }
  });
  return [q, globo];
}

// Cada párrafo marcado con `data-explicacion` pasa a ser una ayuda «?» junto al título de su bloque. El texto sale de
// `TEXTOS.explicaciones[clave]` o, si no está, del propio párrafo. `data-explicacion-en` fija el título (selector).
function montarExplicaciones() {
  document.querySelectorAll("[data-explicacion]").forEach((p, i) => {
    const clave = p.dataset.explicacion;
    const texto = (typeof TEXTOS !== "undefined" && TEXTOS.explicaciones?.[clave]) || p.textContent.trim();
    let ancla = p.dataset.explicacionEn ? document.querySelector(p.dataset.explicacionEn) : p.previousElementSibling;
    if (ancla && !ancla.matches("h1, h2, h3, summary")) ancla = ancla.querySelector("h1, h2, h3, summary");
    if (!ancla || !texto) return;
    const envoltorio = document.createElement("span");
    envoltorio.className = "explicacion";
    const nombre = (ancla.childNodes[0]?.textContent || "").trim() || "este bloque";
    envoltorio.append(...ayuda(nombre, texto, `e${i}`));
    ancla.append(envoltorio);
    p.remove();
  });
}
if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", montarExplicaciones);
else montarExplicaciones();

// Fechas de un periodo (RF-10.14j): se guardan como AAAA o AAAA-MM y se ven y se escriben como MM-AAAA (o AAAA).
function fechaVista(valor) {
  const m = /^(\d{4})-(\d{1,2})$/.exec(String(valor || "").trim());
  return m ? `${m[2].padStart(2, "0")}-${m[1]}` : String(valor || "");
}

function fechaGuardada(valor) {
  const t = String(valor || "").trim();
  const m = /^(\d{1,2})[-/](\d{4})$/.exec(t);
  return m ? `${m[2]}-${m[1].padStart(2, "0")}` : t;
}

function fecha(valor) {
  if (!valor) return "—";
  const d = new Date(valor);
  return Number.isNaN(d.getTime()) ? String(valor) : d.toLocaleDateString("es-ES");
}

const ETIQUETAS = {
  // familias (puestos)
  administracion_oficina: "Administración y oficina", atencion_cliente: "Atención al cliente",
  ventas_comercial: "Ventas y comercial", hosteleria_restauracion: "Hostelería y restauración",
  sanidad_cuidados: "Sanidad y cuidados", educacion_formacion: "Educación y formación",
  logistica_transporte: "Logística y transporte", produccion_operarios: "Producción y operarios",
  construccion_oficios: "Construcción y oficios", desarrollo_software: "Desarrollo de software",
  datos_ia: "Datos e IA", sistemas_redes: "Sistemas y redes", diseno_creatividad: "Diseño y creatividad",
  marketing_comunicacion: "Marketing y comunicación", finanzas_contabilidad: "Finanzas y contabilidad",
  recursos_humanos: "Recursos humanos", legal: "Legal", direccion_gestion: "Dirección y gestión",
  // sectores
  hosteleria_turismo: "Hostelería y turismo", sanidad: "Sanidad", tecnologia: "Tecnología",
  administracion_publica: "Administración pública", comercio_retail: "Comercio y retail",
  educacion: "Educación", industria: "Industria", construccion: "Construcción",
  finanzas_seguros: "Finanzas y seguros", servicios_profesionales: "Servicios profesionales",
  medios_marketing: "Medios y marketing",
  // niveles
  practicas: "Prácticas", junior: "Junior", intermedio: "Intermedio", senior: "Senior",
  direccion: "Dirección", sin_especificar: "Sin especificar",
  otros: "Otros",
  // contrato (D-323)
  freelance: "Autónoma o freelance",
};

function etiqueta(valor) {
  if (valor === null || valor === undefined || valor === "") return "—";
  if (ETIQUETAS[valor]) return ETIQUETAS[valor];
  const t = String(valor).replace(/_/g, " ");
  return t.charAt(0).toUpperCase() + t.slice(1);
}

// Nombres enteros en español (RF-7.4): «ES» → «España», «en» → «Inglés». Sin nombre conocido, el código tal cual.
const NOMBRES_PAIS = new Intl.DisplayNames(["es"], { type: "region" });
const NOMBRES_IDIOMA = new Intl.DisplayNames(["es"], { type: "language" });
function nombrePais(codigo) {
  if (String(codigo || "").toUpperCase() === "REMOTO") return "Remoto (cualquier país)";
  if (!/^[A-Za-z]{2}$/.test(codigo || "")) return codigo;
  try { return NOMBRES_PAIS.of(codigo.toUpperCase()) || codigo; } catch (e) { return codigo; }
}
function nombreIdioma(codigo) {
  if (!/^[A-Za-z]{2,3}$/.test(codigo || "")) return etiqueta(codigo);
  try {
    const n = NOMBRES_IDIOMA.of(String(codigo).toLowerCase());
    return !n || n.toLowerCase() === String(codigo).toLowerCase() ? codigo : n.charAt(0).toUpperCase() + n.slice(1);
  } catch (e) { return codigo; }
}
const MODALIDADES = { remoto: "Remoto", hibrido: "Híbrido", presencial: "Presencial" };
function nombreModalidad(valor) { return MODALIDADES[valor] || ""; }
const JORNADAS = { completa: "Jornada completa", parcial: "Media jornada" };
function nombreOpcion(clave, valor) {
  if (clave === "jornadas") return JORNADAS[valor] || valor;
  if (clave === "paises") return nombrePais(valor);
  if (clave === "idiomas") return nombreIdioma(valor);
  return etiqueta(valor);
}

// --- Casillas por grupo (Preferencias y barra de filtros de Recomendadas) ------------------------
const GRUPOS = [
  ["sectores", "Sector"], ["contratos", "Tipo de contrato"], ["jornadas", "Jornada"],
  ["niveles", "Nivel"], ["paises", "País"], ["idiomas", "Idiomas"],
];

// Un grupo de casillas; cada una con cuántas ofertas tiene entre paréntesis (RF-2.8).
function grupoCasillas(clave, titulo, opciones, marcados, { plegable = false, origen = null, alCambiar = null } = {}) {
  const cont = nodo(plegable ? "details" : "fieldset", null, "grupo");
  cont.dataset.grupo = clave;
  const cabecera = nodo(plegable ? "summary" : "legend", titulo);
  if (origen === "cv") cabecera.append(nodo("span", "desde tu CV", "estado bien"));
  if (plegable && marcados.length) cabecera.append(nodo("span", String(marcados.length), "estado"));
  cont.append(cabecera);
  const caja = nodo("div", null, "casillas");
  // Con más de 2 casillas, «Seleccionar todo» y «Quitar selección» (una sola notificación de cambio).
  if (opciones.length > 2) {
    const masivo = nodo("div", null, "masivo");
    for (const [texto, valor] of [["Seleccionar todo", true], ["Quitar selección", false]]) {
      const b = nodo("button", texto, "secundario enlace");
      b.type = "button";
      b.addEventListener("click", () => {
        for (const i of caja.querySelectorAll("input[type=checkbox]")) i.checked = valor;
        const n = cont.querySelector("summary .estado:not(.bien)");
        if (n) n.textContent = String(valor ? opciones.length : 0);
        if (alCambiar) alCambiar();
      });
      masivo.append(b);
    }
    caja.append(masivo);
  }
  for (const o of opciones) {
    const l = nodo("label", null, "casilla");
    const i = nodo("input");
    i.type = "checkbox";
    i.value = o.valor;
    i.checked = marcados.includes(o.valor);
    if (alCambiar) i.addEventListener("change", alCambiar);
    l.append(i, nodo("span", `${nombreOpcion(clave, o.valor)} (${o.n})`));
    caja.append(l);
  }
  cont.append(caja);
  return cont;
}

function marcadas(cont) {
  return [...cont.querySelectorAll("input:checked")].map((i) => i.value);
}
