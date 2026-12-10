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
  await pintarPendientes();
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

function tarjetaEnvio(envio) {
  const t = TEXTOS.envio.registro;
  const li = nodo("li", null, "tarjeta");
  const titulo = nodo("a", envio.titulo || "Oferta sin título", "titulo-oferta");
  titulo.href = `/candidaturas/${envio.candidatura_id}`;
  const h = nodo("h3");
  h.append(titulo);
  li.append(h, nodo("p", envio.empresa || "Empresa sin indicar"),
    nodo("p", t.estados[envio.estado] + (envio.motivo ? `: ${envio.motivo}` : "")));
  if (envio.modo === "prueba") li.append(nodo("p", t.prueba, "suave"));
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
  return li;
}

async function pintarRegistro() {
  const r = await api("/api/envio/registro");
  if (!r.ok) return avisar(r.motivo, true);
  $("registro").hidden = !r.datos.length;
  $("registro-titulo").textContent = `${TEXTOS.envio.registro.titulo} (${r.datos.length})`;
  $("registro-lista").replaceChildren(...r.datos.map(tarjetaEnvio));
}
