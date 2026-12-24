// «Tu entrevista», en su página (spec 021, RF-21.16; spec 016, RF-16.29 a 16.31): sin empezar, preparando, en curso y hecha, más «Contar algo
// más» y el seguimiento. Todo se pinta con textContent (helper nodo, comun.js). Usa el componente «Respuesta con
// dictado» (dictado.js) y las «Ideas para medirlo» de Perfil (perfil.js). Nada de esto llama al modelo salvo
// «Empezar» y el seguimiento, que encolan la preparación.
const TE = TEXTOS.entrevista;
let perfilActual = null;   // para las «Ideas para medirlo» (ideas.js)
let entrevistaVista = null;
let esperaEntrevista = null;
const saltadas = new Set();   // «Saltar por ahora»: la pregunta sigue pendiente, solo pasa a la siguiente
// Respuesta sugerida (RF-16.38): solo en la memoria de la página, para no volver a pedirla (clave → promesa).
const sugerencias = new Map();
let avisoEntrevista = null;   // lo que hay que decirle tras guardar (líneas quitadas, estilo)
let ofertaEstilo = false;     // la guía está editada: se ofrece «Actualizar con mi entrevista»

async function cargarEntrevista() {
  clearTimeout(esperaEntrevista);
  const r = await api("/api/entrevista");
  const caja = $("entrevista");
  if (!r.ok) { caja.hidden = true; return avisar(r.motivo, true); }
  const e = r.datos;
  entrevistaVista = e;
  caja.hidden = false;
  $("ajustes-entrevista").hidden = false;
  $("dificiles").checked = e.dificiles;
  const cuerpo = $("entrevista-cuerpo");
  cuerpo.replaceChildren();
  if (avisoEntrevista) cuerpo.append(avisoDeEntrevista());
  if (e.estado === "sin_empezar") cuerpo.append(...vistaSinEmpezar());
  else if (e.estado === "preparando") cuerpo.append(vistaPreparando());
  else if (e.estado === "en_curso" && preguntaActual(e)) {
    cuerpo.append(vistaEnCurso(e));
    if (e.respuestas.length) cuerpo.append(respuestasHastaAhora(e));
  }
  else cuerpo.append(...vistaHecha(e));   // tras la última pregunta, igual que hecha (RF-20.20)
  const enCurso = e.estado === "en_curso" && preguntaActual(e);
  if (enCurso) $("entrevista-contar").replaceChildren();   // «Contar algo más» va tras la última pregunta y en hecha
  else pintarContarAlgoMas();
  enfocarPregunta(enCurso);
  cuerpo.querySelector(".alerta[role=status]")?.scrollIntoView({ block: "nearest" });   // que vea lo que se ha quitado
  if (e.estado === "preparando") esperaEntrevista = setTimeout(cargarEntrevista, 3000);
}

// Lo que el filtro ha quitado o cambiado de lo que acaba de escribir, o `null` si nada.
function avisoDelFiltro(d) {
  const lineas = d.lineas_quitadas || [];
  const cambiado = (d.nombres_cambiados || []).length;
  return lineas.length || cambiado ? { lineas, texto: cambiado ? TEXTOS.entidad.escrito : "" } : null;
}

function avisoDeEntrevista() {
  const a = nodo("div", null, "alerta");
  a.setAttribute("role", "status");
  if (avisoEntrevista.lineas?.length) {
    a.append(nodo("p", TE.quitadas));
    const ul = nodo("ul", null, "lista");
    ul.append(...avisoEntrevista.lineas.map((l) => nodo("li", l)));
    a.append(ul);
  }
  if (avisoEntrevista.texto) a.append(nodo("p", avisoEntrevista.texto));
  avisoEntrevista = null;
  return a;
}

async function empezarEntrevista() {
  const r = await api("/api/entrevista", { metodo: "POST", cuerpo: {} });
  if (!r.ok) return avisar(r.motivo, true);
  await cargarEntrevista();
}

function vistaSinEmpezar() {
  const b = nodo("button", TE.empezar, "primario");
  b.type = "button";
  b.addEventListener("click", empezarEntrevista);
  return [nodo("p", TE.intro), nodo("p", TE.delicados, "suave"), b];
}

function vistaPreparando() {
  const c = nodo("div", null, "entrevista-preparando");
  const barra = nodo("progress");   // sin valor: espera de duración no fija
  barra.setAttribute("aria-label", TE.preparando);
  const t = nodo("p", TE.preparando, "suave");
  t.setAttribute("role", "status");
  c.append(t, barra);
  return c;
}

// --- En curso: una pregunta cada vez ---------------------------------------------------------------
function preguntaActual(e) {
  const pendientes = e.preguntas.filter((p) => !p.respondida);
  const libres = pendientes.filter((p) => !saltadas.has(p.clave));
  if (!libres.length) saltadas.clear();
  return (libres.length ? libres : pendientes)[0];
}

async function guardarRespuesta(p, texto, prefiereNo) {
  if (!prefiereNo && !texto.trim()) { avisar(TE.vacia, true); return false; }
  const cuerpo = { origen: "entrevista", clave: p.clave, catalogo: p.n, pregunta: p.texto,
    respuesta: prefiereNo ? "" : texto, prefiere_no: prefiereNo };
  if (p.hueco) cuerpo.hueco = p.hueco;
  const r = await api("/api/entrevista/respuestas", { metodo: "POST", cuerpo });
  if (!r.ok) { avisar(r.motivo, true); return false; }
  const d = r.datos;
  const partes = [];
  if (d.estilo === "reanalizando") partes.push(TE.estilo);
  if (d.estilo === "actualizar") { ofertaEstilo = true; partes.push(TE.estiloEditado); }
  if ((d.nombres_cambiados || []).length) partes.push(TEXTOS.entidad.escrito);
  if ((d.lineas_quitadas || []).length || partes.length) {
    avisoEntrevista = { lineas: d.lineas_quitadas || [], texto: partes.join(" ") };
  }
  return true;
}

let ultimaPregunta = null;
const avanceVivo = () => $("avance-entrevista");

// RF-20.22: al cambiar de pregunta el foco va a la nueva y el avance se anuncia (región `aria-live`).
function enfocarPregunta(p) {
  const clave = p ? p.clave : null;
  const cambio = clave && ultimaPregunta && clave !== ultimaPregunta;
  ultimaPregunta = clave;
  if (!cambio) return;
  const h = document.querySelector("#entrevista-cuerpo .pregunta-entrevista");
  if (h) { h.tabIndex = -1; h.focus(); }
}

function botonDeTexto(texto, alPulsar) {
  const b = nodo("button", texto, "boton-texto");
  b.type = "button";
  b.addEventListener("click", alPulsar);
  return b;
}

// De arriba abajo (RF-20.18): avance, pregunta y «Lo ideal», respuesta con dictado, «Guardar y seguir» y «Saltar»,
// ayuda, salida y, aparte, «Tus respuestas».
function vistaEnCurso(e) {
  const p = preguntaActual(e);
  const c = nodo("div", null, "entrevista-pregunta");
  if (!p) { c.append(nodo("p", TE.hecha)); return c; }
  const n = e.preguntas.findIndex((x) => x.clave === p.clave) + 1;
  const avance = `${TE.partes[p.parte] || ""} · ${TE.avance(n, e.preguntas.length)}`;
  c.append(nodo("p", avance, "etiqueta-mono"));
  avanceVivo().textContent = ultimaPregunta && ultimaPregunta !== p.clave ? avance : "";
  const ideas = nodo("div", null, "ideas-medir");
  const guardar = nodo("button", TE.guardarSeguir, "primario");
  const campo = respuestaConDictado({ etiqueta: p.texto, oculta: true, alEnviar: () => guardar.click() });
  const fila = nodo("div", null, "fila");
  guardar.type = "button";
  guardar.addEventListener("click", async () => {
    guardar.disabled = true;
    if (await guardarRespuesta(p, campo.campo.value, false)) await cargarEntrevista(); else guardar.disabled = false;
  });
  const saltar = nodo("button", TE.saltar, "secundario");
  saltar.type = "button";
  saltar.addEventListener("click", () => { saltadas.add(p.clave); cargarEntrevista(); });
  fila.append(guardar, saltar);
  const sugerencia = nodo("div", null, "sugerencia");
  const ayuda = nodo("div", null, "fila linea-ayuda");
  if (p.origen !== "hueco") ayuda.append(nodo("span", TE.ayudaEmpezar, "suave"), botonSugerencia(p, sugerencia));
  if (p.experiencia_indice !== null && p.experiencia_indice !== undefined) {   // RF-16.11: solo si no tiene cifras
    ayuda.append(botonDeTexto(TEXTOS.ideasBoton, () => mostrarIdeas(ideas, p.experiencia_indice)));
  }
  const salida = nodo("div", null, "fila linea-salida");
  if (p.origen === "hueco" || (p.tipos || []).includes("incómoda")) {   // RF-16.18
    salida.append(botonDeTexto(TE.noContar, async () => { if (await guardarRespuesta(p, "", true)) await cargarEntrevista(); }));
  }
  if (e.estado === "en_curso") salida.append(botonDeTexto(TE.terminar, () => terminarPorHoy(p, campo.campo)));
  c.append(nodo("h3", p.texto, "pregunta-entrevista"), campo.caja, fila, ayuda, sugerencia, ideas, salida);
  return c;
}

// --- Respuesta sugerida (RF-16.38): una orientación al momento; no se guarda y no hay botón de copiar -------
function botonSugerencia(p, caja) {
  const b = nodo("button", TE.sugerenciaBoton, "boton-texto");
  b.type = "button";
  b.addEventListener("click", async () => {
    if (!sugerencias.has(p.clave)) {
      sugerencias.set(p.clave, api("/api/entrevista/sugerencia", { metodo: "POST", cuerpo: { clave: p.clave } }));
    }
    const espera = nodo("p", TE.sugerenciaEspera, "suave");
    espera.setAttribute("role", "status");
    caja.replaceChildren(espera);
    const r = await sugerencias.get(p.clave);
    if (r.ok) return caja.replaceChildren(panelSugerencia(r.datos.sugerencia));
    sugerencias.delete(p.clave);
    const aviso = nodo("p", r.motivo, "alerta");
    aviso.setAttribute("role", "alert");
    caja.replaceChildren(aviso);
    if (r.estado === 429) b.disabled = true;   // sin margen hoy (RF-17.23)
  });
  return b;
}

function panelSugerencia(texto) {
  const panel = nodo("div", null, "panel");
  panel.setAttribute("role", "status");
  const parrafo = nodo("p");
  for (const trozo of texto.split(/(\[[^\]]*\])/)) {
    if (trozo) parrafo.append(trozo.startsWith("[") ? nodo("span", trozo, "hueco") : trozo);
  }
  panel.append(nodo("p", TE.sugerenciaTitulo, "dato"), parrafo, nodo("p", TE.sugerenciaLinea, "suave"));
  return panel;
}

// «Terminar por hoy» (RF-20.19, D-332): guarda lo que haya en el cuadro como «Guardar y seguir», va a Perfil y
// deja la entrevista en curso; con respuestas nuevas, «Cómo escribes» se rehace u ofrece «Actualizar con mi entrevista».
async function terminarPorHoy(p, campo) {
  if (campo.value.trim() && !(await guardarRespuesta(p, campo.value, false))) return;
  const r = await api("/api/entrevista/pausar", { metodo: "POST", cuerpo: {} });
  if (!r.ok) return avisar(r.motivo, true);
  saltadas.clear();   // al volver, abre la primera sin responder
  const partes = [TE.pausada];
  if (r.datos.estilo === "reanalizando") partes.push(TE.estilo);
  if (r.datos.estilo === "actualizar") { ofertaEstilo = true; partes.push(TE.estiloEditado); }
  if (avisoEntrevista?.lineas?.length) partes.push(TE.quitadas);
  if (avisoEntrevista?.texto?.includes(TEXTOS.entidad.escrito)) partes.push(TEXTOS.entidad.escrito);
  avisoEntrevista = null;
  sessionStorage.setItem("horma-aviso", partes.join(" "));   // Perfil lo dice al llegar
  location.assign("/perfil");
}

// --- Hecha: sus respuestas, con Editar y Borrar; y el seguimiento -----------------------------------------
function vistaHecha(e) {
  const salida = [nodo("p", e.sin_responder ? TE.hechaConPendientes(e.sin_responder) : TE.hecha, "suave")];
  if (ofertaEstilo) salida.push(bloqueActualizarEstilo());
  if (e.seguimiento) {
    const b = nodo("button", TE.masPreguntas(e.seguimiento), "primario");
    b.type = "button";
    b.addEventListener("click", empezarEntrevista);
    salida.push(b);
  }
  if (e.sin_responder) salida.push(vistaEnCurso(e), nodo("h3", TE.tusRespuestas, "subtitulo"));
  salida.push(listaDeRespuestas(e));
  return salida;
}

function listaDeRespuestas(e) {
  if (!e.respuestas.length) return nodo("p", TE.sinRespuestas, "suave");
  const ul = nodo("ul", null, "lista-editorial");
  for (const r of e.respuestas) ul.append(filaRespuesta(r));
  return ul;
}

// Con la entrevista a medias, lo ya contestado también se puede ver y corregir
function respuestasHastaAhora(e) {
  const d = nodo("details");
  d.append(nodo("summary", `${TE.tusRespuestas} (${e.respuestas.length})`), listaDeRespuestas(e));
  return d;
}

function bloqueActualizarEstilo() {
  const c = nodo("div", null, "tarjeta");
  c.append(nodo("p", TE.actualizarAviso, "suave"));
  const b = nodo("button", TE.actualizarEstilo, "secundario");
  b.type = "button";
  b.addEventListener("click", async () => {
    const r = await api("/api/estilo/analizar", { metodo: "POST", cuerpo: {} });
    if (!r.ok) return avisar(r.motivo, true);
    ofertaEstilo = false;
    avisar(TE.estilo);
    await cargarEntrevista();
  });
  c.append(b);
  return c;
}

function filaRespuesta(r) {
  const li = nodo("li", null, "tarjeta");
  li.append(nodo("strong", r.pregunta));
  const texto = nodo("p", r.prefiere_no ? TE.declinada : r.respuesta, r.prefiere_no ? "suave" : "");
  li.append(texto);
  const acciones = nodo("div", null, "fila");
  if (!r.prefiere_no) {
    const editar = nodo("button", TE.editar, "secundario");
    editar.type = "button";
    editar.addEventListener("click", () => editarRespuesta(li, r));
    acciones.append(editar);
  }
  const borrar = nodo("button", TE.borrar, "secundario");
  borrar.type = "button";
  borrar.addEventListener("click", () => confirmarBorrado(borrar, r));
  acciones.append(borrar);
  li.append(acciones);
  return li;
}

function editarRespuesta(li, r) {
  const f = nodo("form", null, "editor");
  const campo = respuestaConDictado({ etiqueta: r.pregunta, valor: r.respuesta, alEnviar: () => f.requestSubmit() });
  const fila = nodo("div", null, "fila");
  const cancelar = nodo("button", TE.cancelar, "secundario");
  cancelar.type = "button";
  cancelar.addEventListener("click", () => cargarEntrevista());
  fila.append(nodo("button", TE.guardar), cancelar);
  f.append(campo.caja, fila);
  f.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    if (!campo.campo.value.trim()) return avisar(TE.vacia, true);
    const res = await api(`/api/entrevista/respuestas/${r.id}`, { metodo: "PUT", cuerpo: { respuesta: campo.campo.value } });
    if (!res.ok) return avisar(res.motivo, true);
    avisoEntrevista = avisoDelFiltro(res.datos) || avisoEntrevista;
    avisar(TE.guardada);
    await cargarEntrevista();
  });
  li.replaceChildren(f);
}

function confirmarBorrado(boton, r) {   // dos pasos, sin ventana emergente
  boton.textContent = `${TE.borrar}: confirmar`;
  boton.onclick = async () => {
    const res = await api(`/api/entrevista/respuestas/${r.id}`, { metodo: "DELETE" });
    if (!res.ok) return avisar(res.motivo, true);
    avisar(TE.borrada);
    await cargarEntrevista();
  };
}

// --- «Contar algo más»: siempre, con perfil (RF-16.17) ----------------------------------------------------
function pintarContarAlgoMas() {
  const cont = $("entrevista-contar");
  cont.replaceChildren();
  const abrir = nodo("button", TE.contar, "secundario");
  abrir.type = "button";
  abrir.addEventListener("click", () => {
    abrir.hidden = true;
    const f = nodo("form", null, "editor");
    const campo = respuestaConDictado({ etiqueta: TE.contarAyuda, alEnviar: () => f.requestSubmit() });
    const fila = nodo("div", null, "fila");
    const cancelar = nodo("button", TE.cancelar, "secundario");
    cancelar.type = "button";
    cancelar.addEventListener("click", pintarContarAlgoMas);
    fila.append(nodo("button", TE.guardar), cancelar);
    f.append(campo.caja, fila);
    f.addEventListener("submit", async (ev) => {
      ev.preventDefault();
      if (!campo.campo.value.trim()) return avisar(TE.vacia, true);
      const r = await api("/api/entrevista/respuestas", { metodo: "POST", cuerpo: {
        origen: "contado", pregunta: TE.contar, respuesta: campo.campo.value } });
      if (!r.ok) return avisar(r.motivo, true);
      avisoEntrevista = avisoDelFiltro(r.datos) || avisoEntrevista;
      avisar(TE.guardada);
      await cargarEntrevista();
    });
    cont.append(f);
  });
  cont.append(abrir);
}

// «Incluir preguntas difíciles» (spec 016, RF-16.7b; spec 021, RF-21.24): apagado de fábrica.
function activarAjustes() {
  $("dificiles-texto").textContent = TE.ajusteDificiles;
  $("dificiles-ayuda").textContent = TE.ajusteAyuda;
  const caja = $("dificiles");
  caja.addEventListener("change", async () => {
    const p = await api("/api/entrevista/ajustes", { metodo: "PUT", cuerpo: { dificiles: caja.checked } });
    if (!p.ok) { caja.checked = !caja.checked; avisar(p.motivo, true); }
  });
}

(async () => {
  if (!(await arrancar("/entrevista"))) return;
  activarAjustes();
  await leerUso();
  $("aviso-uso").textContent = usoActual ? textoDeMargen(usoActual) : "";   // RF-17.18
  const p = await api("/api/perfil");
  if (p.ok) perfilActual = p.datos.perfil;
  await cargarEntrevista();
})();
