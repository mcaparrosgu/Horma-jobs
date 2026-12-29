// Los envíos, dentro de cada candidatura (spec 011 y 021, RF-21.41 a 21.43): lo que para un envío (RF-11.10), su
// registro y la línea del envío automático. `cargar()` (candidaturas.js) lo repinta todo.
// Lo escrito y sin mandar en lo pendiente sobrevive a que la lista se repinte.
const borradores = new Map();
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
  await cargar();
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
    const clave = `${envio.id}:${p.campo}`;
    control.value = borradores.get(clave) || "";
    control.addEventListener("input", () => borradores.set(clave, control.value));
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

// Lo que falta en un envío parado, con las tres salidas.
function bloquePendientes(envio) {
  const t = TEXTOS.envio.pendientes;
  const bloque = nodo("div");
  if (envio.modo === "prueba") bloque.append(nodo("p", TEXTOS.envio.registro.prueba, "suave"));
  bloque.append(...envio.pendientes.map((p) => unPendiente(envio, p)));
  const decidir = (accion) => (b) => mandarPendiente(b, `/api/envio/pendientes/${envio.id}/decidir`, { accion });
  const acciones = nodo("div", null, "acciones-datos");
  if (envio.pendientes.some((p) => p.motivo === "eliminatorio")) {
    acciones.append(botonDePendiente(t.igual, "", decidir("igual")));
  }
  if (envio.url) {
    acciones.append(botonDePendiente(t.yo, "secundario", decidir("yo")));
  }
  acciones.append(botonDePendiente(t.descartar, "boton-texto", decidir("descartar")));
  bloque.append(acciones);
  return bloque;
}

// El registro de cada envío (RF-11.13): lo que salió, de dónde sale cada respuesta y sus documentos.
function enlaceNuevo(texto, href) {
  const a = nodo("a", texto);
  a.href = href;
  a.target = "_blank";
  a.rel = "noopener noreferrer";
  return a;
}

// Cuándo sale el que está en la cola.
function cuandoSale(b) {
  const t = TEXTOS.envio.paraEl;
  if (b.es_hoy) return t.hoy;
  return b.es_manana || !b.proxima ? t.manana : t.despues(fecha(b.proxima));
}

function bloqueEnvio(envio, bloque) {
  const t = TEXTOS.envio.registro;
  const caja = nodo("div");
  const cuando = envio.estado === "en_tanda" ? ` · ${cuandoSale(bloque)}` : "";
  caja.append(nodo("p", t.estados[envio.estado] + cuando + (envio.motivo ? `: ${envio.motivo}` : "")));
  if (envio.modo === "prueba") caja.append(nodo("p", t.prueba, "suave"));
  if (envio.respuesta) caja.append(respuestaDeLaEmpresa(envio));
  if (envio.estado === "enviala_tu" && envio.url) caja.append(enlaceNuevo(t.enlace, envio.url));

  const d = nodo("details");
  d.append(nodo("summary", t.ver), nodo("p", t.canales[envio.portal] || t.canales.mentira, "suave"));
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
  caja.append(d);
  if (envio.estado === "en_tanda") caja.append(controlParar(envio));
  if (["enviada", "sin_confirmar"].includes(envio.estado)) caja.append(controlRetirar(envio, bloque));
  return caja;
}

// La etiqueta del correo de la empresa y «Deshacer», en la fila de su envío (RF-11.19b; D-441).
function respuestaDeLaEmpresa(envio) {
  const t = TEXTOS.envio.registro;
  const deshacer = botonDePendiente(t.deshacer, "boton-texto", async (b) => {
    b.disabled = true;
    const r = await api(`/api/envio/respuestas/${envio.respuesta_id}/deshacer`, { metodo: "POST" });
    if (!r.ok) { b.disabled = false; return avisar(r.motivo, true); }
    await cargar();
  });
  const clase = envio.respuesta === "rechazo" ? "estado apagado" : "estado bien";
  const linea = nodo("div", null, "respuesta-empresa");
  linea.append(nodo("span", t.respuestas[envio.respuesta], clase), deshacer);
  return linea;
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
    await cargar();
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
  await cargar();
}

function proponerPausa() {
  const t = TEXTOS.envio.bloque;
  const caja = nodo("div");
  caja.append(nodo("p", t.proponer), filaDeBotones(
    botonDePendiente(t.siPausar, "", () => ponerPausa(true)),
    botonDePendiente(t.no, "boton-texto", () => caja.remove())));
  $("bloque-cuerpo").append(caja);
}

// «Horma envía por ti», en una línea (RF-21.42): «Parar todo» queda siempre a la vista (RF-11.22b).
function pintarBloque(b, enTanda) {
  const t = TEXTOS.envio.bloque;
  $("bloque-envio").hidden = !b.mostrar;
  if (!b.mostrar) return;
  const estado = b.apagado ? t.apagado : !b.activo ? t.inactivo : b.pausado ? t.pausado : null;
  const linea = nodo("div", null, "linea-envio");
  if (estado) linea.append(nodo("p", estado));
  if (b.activo) linea.append(nodo("p", t.hoy(b.enviadas_hoy, b.tope)));
  if (b.modo === "prueba") linea.append(nodo("p", TEXTOS.envio.registro.prueba, "suave"));
  const botones = [];
  if (b.activo && b.pausado) botones.push(botonDePendiente(t.reanudar, "secundario", () => ponerPausa(false)));
  if (b.activo || enTanda) {
    botones.push(botonDePendiente(t.pararTodo, "secundario", async (boton) => {
      boton.disabled = true;
      const r = await api("/api/envio/parar", { metodo: "POST" });
      if (!r.ok) { boton.disabled = false; return avisar(r.motivo, true); }
      await cargar();
      avisar(t.pararTodoHecho);
    }));
  }
  const ver = nodo("a", t.ajustes, "boton secundario");
  ver.href = "/envio-automatico";
  linea.append(filaDeBotones(...botones, ver));
  $("bloque-cuerpo").replaceChildren(linea);
}
