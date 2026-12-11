// «Pendientes de ti» (spec 011, RF-11.10): lo que para un envío, en Candidaturas.
function controlDePendiente(p) {
  if (p.opciones.length) {
    const s = nodo("select");
    s.append(new Option(TEXTOS.envio.pendientes.elige, ""), ...p.opciones.map((o) => new Option(o, o)));
    return s;
  }
  const i = nodo(p.tipo === "texto_largo" ? "textarea" : "input");
  if (p.tipo === "fecha") i.type = "date";
  i.maxLength = 4000;
  return i;
}

async function mandarPendiente(boton, ruta, cuerpo) {
  boton.disabled = true;
  const r = await api(ruta, { metodo: "POST", cuerpo });
  boton.disabled = false;
  if (!r.ok) return avisar(r.motivo, true);
  avisar("");
  await Promise.all([pintarPendientes(), pintarEnvios()]);
}

function botonDePendiente(texto, clase, alPulsar) {
  const b = nodo("button", texto, clase);
  b.type = "button";
  b.addEventListener("click", () => alPulsar(b));
  return b;
}

function unPendiente(envio, p) {
  const t = TEXTOS.envio.pendientes;
  const ruta = `/api/envio/pendientes/${envio.id}`;
  const caja = nodo("form", null, "pendiente");
  caja.addEventListener("submit", (e) => e.preventDefault());
  caja.append(nodo("p", t.motivos[p.motivo], "suave"), nodo("p", p.etiqueta));
  if (p.enlace) {
    const a = nodo("a", t.politica);
    a.href = p.enlace;
    a.target = "_blank";
    a.rel = "noopener noreferrer";
    caja.append(a);
  }
  const casilla = ["consentimiento", "declaracion"].includes(p.motivo) && p.tipo === "casilla";
  if (casilla) {
    caja.append(botonDePendiente(t.marcar[p.motivo], "secundario",
      (b) => mandarPendiente(b, ruta, { campo: p.campo, valor: "marcada" })));
  } else if (["pregunta", "dato", "consentimiento", "declaracion"].includes(p.motivo)) {
    const control = controlDePendiente(p);
    caja.append(campo(t.tuRespuesta, control));
    let guardar = null;
    if (p.motivo === "pregunta") {
      guardar = nodo("input");
      guardar.type = "checkbox";
      const l = nodo("label", null, "casilla");
      l.append(guardar, nodo("span", t.guardar));
      caja.append(l);
    }
    caja.append(botonDePendiente(t.responder, "secundario", (b) => {
      if (!control.value.trim()) return control.focus();
      mandarPendiente(b, ruta, { campo: p.campo, valor: control.value, guardar: Boolean(guardar && guardar.checked) });
    }));
  }
  return caja;
}

function tarjetaPendiente(envio) {
  const t = TEXTOS.envio.pendientes;
  const li = nodo("li", null, "tarjeta");
  const enlace = nodo("a", envio.titulo || "Oferta sin título", "titulo-oferta");
  enlace.href = `/candidaturas/${envio.candidatura_id}`;
  const h = nodo("h3");
  h.append(enlace);
  li.append(h, nodo("p", envio.empresa || "Empresa sin indicar"));
  li.append(...envio.pendientes.map((p) => unPendiente(envio, p)));
  const decidir = (accion) => (b) => mandarPendiente(b, `/api/envio/pendientes/${envio.id}/decidir`, { accion });
  const acciones = nodo("div", null, "acciones-datos");
  if (envio.pendientes.some((p) => p.motivo === "eliminatorio")) {
    acciones.append(botonDePendiente(t.igual, "", decidir("igual")));
  }
  if (envio.url) {
    acciones.append(botonDePendiente(t.yo, "secundario", decidir("yo")));
  }
  acciones.append(botonDePendiente(t.descartar, "boton-texto", decidir("descartar")));
  li.append(acciones);
  return li;
}

async function pintarPendientes() {
  const r = await api("/api/envio/pendientes");
  if (!r.ok) return avisar(r.motivo, true);
  $("pendientes").hidden = !r.datos.length;
  $("pendientes-titulo").textContent = `${TEXTOS.envio.pendientes.titulo} (${r.datos.length})`;
  $("pendientes-lista").replaceChildren(...r.datos.map(tarjetaPendiente));
}

// El registro de cada envío (RF-11.13): lo que salió, de dónde sale cada respuesta y sus documentos.
function enlaceNuevo(texto, href) {
  const a = nodo("a", texto);
  a.href = href;
  a.target = "_blank";
  a.rel = "noopener noreferrer";
  return a;
}

function tarjetaEnvio(envio, bloque) {
  const t = TEXTOS.envio.registro;
  const li = nodo("li", null, "tarjeta");
  const titulo = nodo("a", envio.titulo || "Oferta sin título", "titulo-oferta");
  titulo.href = `/candidaturas/${envio.candidatura_id}`;
  const h = nodo("h3");
  h.append(titulo);
  li.append(h, nodo("p", envio.empresa || "Empresa sin indicar"),
    nodo("p", t.estados[envio.estado] + (envio.motivo ? `: ${envio.motivo}` : "")));
  if (envio.modo === "prueba" && !bloque?.mostrar) li.append(nodo("p", t.prueba, "suave"));
  if (envio.estado === "enviala_tu" && envio.url) li.append(enlaceNuevo(t.enlace, envio.url));

  const d = nodo("details");
  d.append(nodo("summary", t.ver), nodo("p", t.canal, "suave"));
  if (envio.enviado_en) d.append(nodo("p", t.enviadaEl(new Date(envio.enviado_en).toLocaleString("es-ES")), "suave"));
  d.append(nodo("p", t.coste(envio.coste), "suave"));
  const lista = nodo("dl", null, "registro-datos");
  for (const r of envio.respuestas) {
    const valor = r.origen === "datos" ? t.cifrado : r.valor || t.blanco;
    const origen = r.origen ? ` (${t.origenes[r.origen]})` : "";
    lista.append(nodo("dt", r.etiqueta || r.campo), nodo("dd", valor + origen));
  }
  const enlaces = nodo("p", null, "registro-enlaces");
  for (const cual of envio.documentos) {
    enlaces.append(enlaceNuevo(t.documentos[cual], `/api/envio/registro/${envio.id}/${cual}`));
  }
  if (envio.enlace_politica) enlaces.append(enlaceNuevo(t.politica, envio.enlace_politica));
  d.append(lista, enlaces);
  li.append(d);
  if (envio.estado === "en_tanda") li.append(controlParar(envio));
  if (["enviada", "sin_confirmar"].includes(envio.estado)) li.append(controlRetirar(envio, bloque));
  return li;
}

// «Parar» una (RF-11.22c): antes de la tanda se cancela; después, el texto para retirarla lo manda ella.
function controlParar(envio) {
  const t = TEXTOS.envio.pararUno;
  const d = nodo("details");
  d.append(nodo("summary", t.boton));
  const s = nodo("select");
  s.append(...Object.entries(t.opciones).map(([valor, texto]) => new Option(texto, valor)));
  const b = botonDePendiente(t.boton, "secundario", async (boton) => {
    boton.disabled = true;
    const r = await api(`/api/envio/parar/${envio.id}`, { metodo: "POST", cuerpo: { porque: s.value } });
    if (!r.ok) { boton.disabled = false; return avisar(r.motivo, true); }
    await Promise.all([pintarPendientes(), pintarEnvios()]);
    if (r.datos.proponer_pausa) proponerPausa();
  });
  d.append(campo(t.porque, s), b);
  return d;
}

function controlRetirar(envio, bloque) {
  const t = TEXTOS.envio.retirar;
  const d = nodo("details");
  const texto = nodo("textarea");
  texto.readOnly = true;
  texto.rows = 7;
  texto.value = t.texto(envio.titulo || "sin título", envio.empresa || "su empresa", bloque.nombre || "");
  const copiar = botonDePendiente(t.copiar, "secundario", async () => {
    await navigator.clipboard.writeText(texto.value);
    avisar(t.copiado);
  });
  d.append(nodo("summary", t.titulo), nodo("p", t.ayuda, "suave"), campo(t.etiqueta, texto), copiar);
  return d;
}

function filaDeBotones(...botones) {
  const f = nodo("div", null, "acciones-datos");
  f.append(...botones);
  return f;
}

async function ponerPausa(pausado) {
  const r = await api("/api/envio/ajustes", { metodo: "PUT", cuerpo: { pausado } });
  if (!r.ok) return avisar(r.motivo, true);
  await pintarEnvios();
}

function proponerPausa() {
  const t = TEXTOS.envio.bloque;
  const caja = nodo("div");
  caja.append(nodo("p", t.proponer), filaDeBotones(
    botonDePendiente(t.siPausar, "", () => ponerPausa(true)),
    botonDePendiente(t.no, "boton-texto", () => caja.remove())));
  $("bloque-cuerpo").append(caja);
}

// «Horma envía por ti» (RF-11.22): «Parar todo» queda siempre a la vista (RF-11.22b).
function pintarBloque(b) {
  const t = TEXTOS.envio.bloque;
  $("bloque-envio").hidden = !b.mostrar;
  if (!b.mostrar) return;
  $("bloque-titulo").textContent = TEXTOS.envio.titulo;
  const estado = b.apagado ? t.apagado : !b.activo ? t.inactivo : b.pausado ? t.pausado : t.activo;
  const lineas = [nodo("p", estado), nodo("p", t.hoy(b.enviadas_hoy, b.tope), "suave")];
  if (b.proxima && !b.apagado) {
    lineas.push(nodo("p", t.proxima(cuandoSale(b), b.hora), "suave"));
  }
  if (b.modo === "prueba") lineas.push(nodo("p", TEXTOS.envio.registro.prueba, "suave"));
  const ver = nodo("a", t.ver, "boton secundario");
  ver.href = "/configuracion#ajustes-envio";
  const botones = [ver];
  if (b.activo) {
    botones.push(botonDePendiente(b.pausado ? t.reanudar : t.pausar, "secundario", () => ponerPausa(!b.pausado)));
  }
  botones.push(botonDePendiente(t.pararTodo, "secundario", async (boton) => {
    boton.disabled = true;
    const r = await api("/api/envio/parar", { metodo: "POST" });
    if (!r.ok) { boton.disabled = false; return avisar(r.motivo, true); }
    await Promise.all([pintarPendientes(), pintarEnvios()]);
    avisar(t.pararTodoHecho);
  }));
  $("bloque-cuerpo").replaceChildren(...lineas, filaDeBotones(...botones));
}

function cuandoSale(b) {
  if (b.es_hoy) return "hoy";
  if (b.es_manana) return "mañana";
  return `el ${fecha(b.proxima)}`;
}

function pintarLista(id, titulo, envios, bloque) {
  $(id).hidden = !envios.length;
  $(`${id}-titulo`).textContent = `${titulo} (${envios.length})`;
  $(`${id}-lista`).replaceChildren(...envios.map((e) => tarjetaEnvio(e, bloque)));
}

async function pintarEnvios() {
  const [b, r] = await Promise.all([api("/api/envio/bloque"), api("/api/envio/registro")]);
  if (!b.ok) return avisar(b.motivo, true);
  if (!r.ok) return avisar(r.motivo, true);
  pintarBloque(b.datos);
  const de = (...estados) => r.datos.filter((e) => estados.includes(e.estado));
  const t = TEXTOS.envio;
  const para = b.datos.es_hoy ? t.paraEl.hoy : b.datos.es_manana || !b.datos.proxima ? t.paraEl.manana
    : t.paraEl.despues(fecha(b.datos.proxima));
  pintarLista("para", para, de("en_tanda", "enviando"), b.datos);
  pintarLista("enviadas", t.enviadas, de("enviada", "sin_confirmar", "fallida"), b.datos);
  pintarLista("tuyas", t.tuyas, de("enviala_tu"), b.datos);
}
