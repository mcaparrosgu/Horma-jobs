// Candidaturas (spec 021, RF-21.40 a 21.43): una sola lista, con «Te toca a ti» primero.
// Un solo estado visible por candidatura (RF-10.7); el reparto en chips, chipDe (textos.js).
let temporizador = null;
let busqueda = "";   // solo filtra lo ya cargado
let chip = null;     // sin chip pulsado, se ve todo
let cargadas = null;

function botonDeTarjeta(texto, c) {
  if (texto !== "Reintentar") {
    const a = nodo("a", texto, "boton");
    a.href = `/candidaturas/${c.id}`;
    return a;
  }
  return botonDePendiente(texto, "", async (b) => {
    b.disabled = true;
    const r = await api(`/api/candidaturas/${c.id}/reintentar`, { metodo: "POST" });
    if (!r.ok) avisar(r.motivo, true);
    await cargar();
  });
}

// «Ya he contestado» (D-443): quita el aviso; la etiqueta del envío se queda.
function botonContestado(envios) {
  return botonDePendiente(TEXTOS.envio.registro.contestado, "boton-texto", async (b) => {
    b.disabled = true;
    for (const e of envios.filter((x) => x.respuesta === "piden_informacion" && !x.contestada)) {
      const r = await api(`/api/envio/respuestas/${e.respuesta_id}/contestada`, { metodo: "POST" });
      if (!r.ok) { b.disabled = false; return avisar(r.motivo, true); }
    }
    await cargar();
  });
}

function tarjetaCandidatura(c) {
  const li = nodo("li", null, "tarjeta");
  const enlace = nodo("a", c.titulo || "Oferta sin título", "titulo-oferta");
  enlace.href = `/candidaturas/${c.id}`;
  const h = nodo("h3");
  h.append(enlace);
  li.append(h, nodo("p", c.empresa || "Empresa sin indicar"));
  const visible = estadoVisible(c.estado, c.preparacion, c.espera);
  const apagado = ["Preparando", "En espera", "Guardada"].includes(visible);
  li.append(nodo("span", visible, visible === "No se pudo preparar" ? "estado error" : apagado ? "estado apagado" : "estado bien"));
  if (c.estado === "cerrada" && c.motivo_cierre) li.append(nodo("span", MOTIVOS_CIERRE[c.motivo_cierre] || c.motivo_cierre, "estado apagado"));
  li.append(nodo("p", `Último cambio: ${fecha(c.actualizado_en)}`, "suave"));
  if (c.estado === "borrador" && c.preparacion === "en_espera") li.append(bloqueEnEspera(c, cargar));
  const parados = cargadas.pendientes.filter((e) => e.candidatura_id === c.id);
  const envios = cargadas.registro.filter((e) => e.candidatura_id === c.id);
  if (parados.length) {
    li.append(nodo("p", TE_TOCA.parado), ...parados.map(bloquePendientes));
  } else if (pideInformacion(c, envios)) {
    const acciones = nodo("div", null, "respuesta-empresa");
    acciones.append(botonDeTarjeta("Abrir", c), botonContestado(envios));
    li.append(nodo("p", TE_TOCA.piden), acciones);
  } else if (chipDe(c, false) === "toca") {
    const [frase, boton] = envios.some((e) => e.estado === "en_tanda") ? TE_TOCA.enCola : TE_TOCA[visible];
    li.append(nodo("p", frase), botonDeTarjeta(boton, c));
  }
  li.append(...envios.map((e) => bloqueEnvio(e, cargadas.bloque)));
  return li;
}

// `soloSiCambia`: el repaso automático no repinta (ni cierra lo desplegado) si no hay nada nuevo.
async function cargar({ soloSiCambia = false } = {}) {
  clearTimeout(temporizador);
  const [r, p, g, b] = await Promise.all([api("/api/candidaturas"), api("/api/envio/pendientes"),
    api("/api/envio/registro"), api("/api/envio/bloque"), leerUso()]);
  const fallo = [r, p, g, b].find((x) => !x.ok);
  if (fallo) return avisar(fallo.motivo, true);
  const nuevas = {
    total: r.datos.total,
    todas: r.datos.columnas.flatMap((c) => c.candidaturas)
      .sort((x, y) => new Date(y.actualizado_en) - new Date(x.actualizado_en) || y.id - x.id),
    pendientes: p.datos,
    registro: g.datos.filter((e) => e.estado in TEXTOS.envio.registro.estados),
    bloque: b.datos,
  };
  const igual = soloSiCambia && JSON.stringify(nuevas) === JSON.stringify(cargadas);
  cargadas = nuevas;
  if (!igual) {
    pintarUso();
    pintarBloque(cargadas.bloque, cargadas.registro.some((e) => ["en_tanda", "enviando"].includes(e.estado)));
    pintar();
  }
  if (cargadas.todas.some((x) => x.preparacion === "en_curso")) {
    temporizador = setTimeout(() => cargar({ soloSiCambia: true }), 3000);
  }
}

// Arriba (RF-17.14 a 17.18): cuántas le quedan y hasta cuándo, nunca dinero. Y la pregunta de las guardadas.
function pintarUso() {
  const u = usoActual;
  const panel = $("uso");
  panel.hidden = !u;
  $("guardadas").hidden = !(u && u.guardadas);
  if (!u) return;
  // Con candidaturas no hay botón de ejemplo (RF-21.43): tampoco la frase que lo nombra.
  const lineas = [...lineasDeUso(u), textoDeMargen(u)].filter(Boolean)
    .map((t) => (cargadas.total ? t.replace(" Mira un ejemplo.", "") : t));
  panel.replaceChildren(...lineas.map((t) => nodo("p", t)));
  if (u.aviso === "sin_plan") panel.append(accionesGratuito(cargar, { ejemplo: !cargadas.total }));
  else {
    if (u.compra) {
      const comprar = nodo("div", null, "acciones-datos");
      comprar.append(...botonesDeCompra(u));
      panel.append(comprar);
    }
    panel.append(nodo("p", USO.soloCuentan, "suave"));
  }
  if (!u.guardadas) return;
  const pregunta = preguntaDeGuardadas(u.guardadas);
  const b = nodo("button", pregunta.boton, "primario-mov");
  b.type = "button";
  b.addEventListener("click", async () => {
    b.disabled = true;
    const r = await api("/api/candidaturas/guardadas/preparar", { metodo: "POST" });
    if (!r.ok) avisar(r.motivo, true);
    await cargar();
  });
  $("guardadas").replaceChildren(nodo("p", pregunta.texto), b);
}

function pintar() {
  const todas = cargadas.todas.filter((c) => coincideBusqueda(busqueda, [c.titulo, c.empresa]));
  const parados = new Set(cargadas.pendientes.map((e) => e.candidatura_id));
  const esperan = (c) => parados.has(c.id)
    || pideInformacion(c, cargadas.registro.filter((e) => e.candidatura_id === c.id));
  const grupos = Object.entries(CHIPS_CANDIDATURAS).map(([valor, [texto, titulo]]) =>
    ({ valor, texto, titulo, candidaturas: todas.filter((c) => chipDe(c, esperan(c)) === valor) }));
  $("chips").hidden = !cargadas.total;
  $("chips").replaceChildren(...grupos.map((g) => {
    const b = nodo("button", `${g.texto} (${g.candidaturas.length})`, "secundario chip");
    b.type = "button";
    b.setAttribute("aria-pressed", String(g.valor === chip));
    b.addEventListener("click", () => {
      chip = chip === g.valor ? null : g.valor;   // pulsado otra vez, vuelve a verse todo
      pintar();
    });
    return b;
  }));
  const vistos = grupos.filter((g) => g.candidaturas.length && (!chip || g.valor === chip));
  $("lista").replaceChildren(...vistos.map((g) => {
    const s = nodo("section");
    const ul = nodo("ul", null, "lista");
    ul.append(...g.candidaturas.map(tarjetaCandidatura));
    s.append(nodo("h2", g.titulo, "subtitulo"), ul);
    return s;
  }));
  // RF-21.6: en la lista, solo la primera acción pendiente lleva color, sea un enlace o «Responder».
  $("lista").querySelectorAll(".pendiente > button, a.boton, button:not(.secundario, .boton-texto)").forEach((b, i) => {
    b.classList.toggle("primario", !i);
    b.classList.toggle("secundario", i > 0);
  });
  const sinNada = !cargadas.total ? TEXTOS.sinCandidaturas
    : !todas.length ? "Ninguna candidatura coincide con la búsqueda." : !vistos.length ? "Ninguna." : "";
  $("vacio").textContent = sinNada;
  $("vacio").hidden = !sinNada;
}

$("vista").addEventListener("submit", (e) => e.preventDefault());
$("busqueda").addEventListener("input", () => { busqueda = $("busqueda").value; if (cargadas) pintar(); });

(async () => {
  if (!(await arrancar("/candidaturas"))) return;
  await cargar();
})();
