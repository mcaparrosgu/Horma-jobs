// «Tu entrevista», una conversación en su página (spec 021, RF-21.16 y RF-21.33 a 21.39; spec 016, RF-16.29 a 16.31):
// sin empezar, preparando, en curso y hecha, más «Contar algo más» y el seguimiento. Todo se pinta con textContent (helper nodo, comun.js). Usa el componente «Respuesta con
// dictado» (dictado.js) y las «Ideas para medirlo» de Perfil (perfil.js). Nada de esto llama al modelo salvo
// «Empezar» y el seguimiento, que encolan la preparación.
const TE = TEXTOS.entrevista;
let perfilActual = null;   // para las «Ideas para medirlo» (ideas.js)
let entrevistaVista = null;
let esperaEntrevista = null;
const saltadas = new Set();   // «Saltar por ahora»: la pregunta sigue pendiente, solo pasa a la siguiente
// Respuesta sugerida (RF-16.38): solo en la memoria de la página, para no volver a pedirla (clave → promesa).
const sugerencias = new Map();
// Lo escrito y sin enviar (clave de la pregunta, o «contado»): sobrevive a que la pantalla se repinte (RF-21.39).
const borradores = new Map();
let avisoEntrevista = null;   // lo que hay que decirle tras guardar (líneas quitadas, estilo)
let ofertaEstilo = false;     // la guía está editada: se ofrece «Actualizar con mi entrevista»

async function cargarEntrevista() {
  clearTimeout(esperaEntrevista);
  const r = await api("/api/entrevista");
  const caja = $("entrevista");
  caja.hidden = false;
  // Si no carga, lo que ya había en pantalla se queda (RF-21.39).
  if (!r.ok) return $("entrevista-fallo").replaceChildren(conReintento(r.motivo, cargarEntrevista));
  $("entrevista-fallo").replaceChildren();
  const e = r.datos;
  entrevistaVista = e;
  $("ajustes-entrevista").hidden = false;
  $("dificiles").checked = e.dificiles;
  const cuerpo = $("entrevista-cuerpo");
  cuerpo.replaceChildren();
  const enCurso = e.estado === "en_curso" && preguntaActual(e);
  if (enCurso) cuerpo.append(barraDePreguntas(e));
  cuerpo.append(mensajeDeHorma(TE.delicados));   // el primero, entero y antes de cualquier caja (RF-21.35)
  if (e.estado === "sin_empezar") cuerpo.append(...vistaSinEmpezar());
  else if (e.estado === "preparando") cuerpo.append(vistaPreparando());
  else if (e.estado === "en_curso" && preguntaActual(e)) {
    cuerpo.append(...conversacionPrevia(e));
    if (avisoEntrevista) cuerpo.append(avisoDeEntrevista());
    cuerpo.append(vistaEnCurso(e));
  }
  else cuerpo.append(...vistaHecha(e));   // tras la última pregunta, igual que hecha (RF-20.20)
  if (enCurso) $("entrevista-contar").replaceChildren();   // «Contar algo más» va tras la última pregunta y en hecha
  else pintarContarAlgoMas();
  enfocarPregunta(enCurso);
  cuerpo.querySelector(".alerta[role=status]")?.scrollIntoView({ block: "nearest" });   // que vea lo que se ha quitado
  if (e.estado === "preparando") esperaEntrevista = setTimeout(cargarEntrevista, 3000);
}

function conReintento(motivo, reintentar) {
  const a = nodo("div", null, "alerta");
  a.setAttribute("role", "alert");
  const b = nodo("button", TE.reintentar, "secundario");
  b.type = "button";
  b.addEventListener("click", reintentar);
  a.append(nodo("p", motivo), b);
  return a;
}

function mensajeDeHorma(...hijos) {
  const m = nodo("div", null, "mensaje de-horma");
  m.append(...hijos.map((h) => (typeof h === "string" ? nodo("p", h) : h)));
  return m;
}

function barraDePreguntas(e) {   // «Pregunta 3 de 11» con una barra fina (RF-21.34)
  const p = preguntaActual(e);
  const n = e.preguntas.findIndex((x) => x.clave === p.clave) + 1;
  const barra = nodo("div", null, "barra-avance");
  const pista = nodo("div", null, "pista");
  pista.setAttribute("aria-hidden", "true");
  const relleno = nodo("div", null, "relleno");
  relleno.style.width = `${(100 * n) / e.preguntas.length}%`;
  pista.append(relleno);
  const avance = TE.avance(n, e.preguntas.length);
  barra.append(nodo("span", avance, "texto"), pista);
  avanceVivo().textContent = ultimaPregunta && ultimaPregunta !== p.clave ? avance : "";
  return barra;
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
  return [mensajeDeHorma(TE.intro), b];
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

// `null` si se guarda; si no, lo que ha fallado.
async function guardarRespuesta(p, texto, prefiereNo) {
  const cuerpo = { origen: "entrevista", clave: p.clave, catalogo: p.n, pregunta: p.texto,
    respuesta: prefiereNo ? "" : texto, prefiere_no: prefiereNo };
  if (p.hueco) cuerpo.hueco = p.hueco;
  const r = await api("/api/entrevista/respuestas", { metodo: "POST", cuerpo });
  if (!r.ok) return r.motivo;
  borradores.delete(p.clave);
  avisar("");
  const d = r.datos;
  const partes = [];
  if (d.estilo === "reanalizando") partes.push(TE.estilo);
  if (d.estilo === "actualizar") { ofertaEstilo = true; partes.push(TE.estiloEditado); }
  if ((d.nombres_cambiados || []).length) partes.push(TEXTOS.entidad.escrito);
  if ((d.lineas_quitadas || []).length || partes.length) {
    avisoEntrevista = { lineas: d.lineas_quitadas || [], texto: partes.join(" ") };
  }
  return null;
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

// La pregunta de Horma y, debajo, la caja (RF-21.36 y 21.37): chips encima; «Saltar» y la salida, debajo.
function vistaEnCurso(e) {
  const p = preguntaActual(e);
  const c = nodo("div", null, "entrevista-pregunta");
  if (!p) { c.append(mensajeDeHorma(TE.hecha)); return c; }
  const fallo = nodo("div");
  let guardar = null;
  const intentar = async (accion) => {
    fallo.replaceChildren();
    guardar.disabled = true;
    const motivo = await accion();
    guardar.disabled = false;
    if (motivo) fallo.replaceChildren(conReintento(motivo, () => intentar(accion)));
  };
  const campo = respuestaConDictado({
    etiqueta: p.texto, oculta: true, valor: borradores.get(p.clave) || "",
    alCambiar: (t) => borradores.set(p.clave, t), botonEnviar: TE.guardarSeguir,
    alEnviar: () => intentar(async () => {
      if (!campo.campo.value.trim()) { avisar(TE.vacia, true); return null; }
      const motivo = await guardarRespuesta(p, campo.campo.value, false);
      if (!motivo) await cargarEntrevista();
      return motivo;
    }),
  });
  guardar = campo.enviar;
  const chips = nodo("div", null, "fila chips-estado");
  const sugerencia = nodo("div", null, "sugerencia");
  const ideas = nodo("div", null, "ideas-medir");
  if (p.origen !== "hueco") chips.append(botonSugerencia(p, sugerencia));
  if (p.experiencia_indice !== null && p.experiencia_indice !== undefined) {   // RF-16.11: solo si no tiene cifras
    const b = nodo("button", TEXTOS.ideasBoton, "secundario");
    b.type = "button";
    b.addEventListener("click", () => mostrarIdeas(ideas, p.experiencia_indice));
    chips.append(b);
  }
  const salida = nodo("div", null, "fila linea-salida");
  salida.append(botonDeTexto(TE.saltar, () => { saltadas.add(p.clave); cargarEntrevista(); }));
  if (p.origen === "hueco" || (p.tipos || []).includes("incómoda")) {   // RF-16.18
    salida.append(botonDeTexto(TE.noContar, () => intentar(async () => {
      const motivo = await guardarRespuesta(p, "", true);
      if (!motivo) await cargarEntrevista();
      return motivo;
    })));
  }
  if (e.estado === "en_curso") salida.append(botonDeTexto(TE.terminar, () => intentar(() => terminarPorHoy(p, campo.campo))));
  c.append(mensajeDeHorma(nodo("h3", p.texto, "pregunta-entrevista")), chips, sugerencia, ideas, campo.caja,
    nodo("p", TE.soloProfesional, "suave solo-profesional"), fallo, salida);
  return c;
}

// --- Respuesta sugerida (RF-16.38): una orientación al momento; no se guarda y no hay botón de copiar -------
function botonSugerencia(p, caja) {
  const b = nodo("button", TE.sugerenciaBoton, "secundario");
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
  if (campo.value.trim()) {
    const motivo = await guardarRespuesta(p, campo.value, false);
    if (motivo) return motivo;
  }
  const r = await api("/api/entrevista/pausar", { metodo: "POST", cuerpo: {} });
  if (!r.ok) return r.motivo;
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

// --- Hecha y lo ya contestado: la conversación, con Editar y Borrar; y el seguimiento -----------------------
function vistaHecha(e) {
  const salida = [mensajeDeHorma(e.sin_responder ? TE.hechaConPendientes(e.sin_responder) : TE.hecha)];
  if (avisoEntrevista) salida.push(avisoDeEntrevista());
  if (ofertaEstilo) salida.push(bloqueActualizarEstilo());
  if (e.seguimiento) {
    const b = nodo("button", TE.masPreguntas(e.seguimiento), "primario");
    b.type = "button";
    b.addEventListener("click", empezarEntrevista);
    salida.push(b);
  }
  salida.push(...conversacionPrevia(e));
  if (e.sin_responder) salida.push(vistaEnCurso(e));
  return salida;
}

function conversacionPrevia(e) {
  if (!e.respuestas.length) return e.estado === "en_curso" ? [] : [nodo("p", TE.sinRespuestas, "suave")];
  return e.respuestas.map(turnoRespondido);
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

// Lo ya respondido: la pregunta y su respuesta plegada a dos líneas (RF-21.33).
function turnoRespondido(r) {
  const turno = nodo("div", null, "turno");
  const suya = nodo("div", null, "mensaje de-usuario");
  suya.append(nodo("p", r.prefiere_no ? TE.declinada : r.respuesta, `respuesta-plegada${r.prefiere_no ? " suave" : ""}`));
  const acciones = nodo("div", null, "fila acciones-turno");
  if (!r.prefiere_no) acciones.append(botonDeTexto(TE.editar, () => editarRespuesta(suya, r)));
  const borrar = botonDeTexto(TE.borrar, () => {});
  borrar.onclick = () => confirmarBorrado(borrar, r);
  acciones.append(borrar);
  suya.append(acciones);
  turno.append(mensajeDeHorma(r.pregunta), suya);
  return turno;
}

// Guardar de «Editar» y «Contar algo más»: si falla, mensaje y «Reintentar», y el formulario sigue como está.
function falloDeFormulario(f, motivo) {
  f.querySelector(".alerta")?.remove();
  f.append(conReintento(motivo, () => f.requestSubmit()));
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
    if (!res.ok) return falloDeFormulario(f, res.motivo);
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
    const campo = respuestaConDictado({ etiqueta: TE.contarAyuda, valor: borradores.get("contado") || "",
      alCambiar: (t) => borradores.set("contado", t), alEnviar: () => f.requestSubmit() });
    const fila = nodo("div", null, "fila");
    const cancelar = nodo("button", TE.cancelar, "secundario");
    cancelar.type = "button";
    cancelar.addEventListener("click", () => { borradores.delete("contado"); pintarContarAlgoMas(); });
    fila.append(nodo("button", TE.guardar), cancelar);
    f.append(campo.caja, fila);
    f.addEventListener("submit", async (ev) => {
      ev.preventDefault();
      if (!campo.campo.value.trim()) return avisar(TE.vacia, true);
      const r = await api("/api/entrevista/respuestas", { metodo: "POST", cuerpo: {
        origen: "contado", pregunta: TE.contar, respuesta: campo.campo.value } });
      if (!r.ok) return falloDeFormulario(f, r.motivo);
      borradores.delete("contado");
      avisoEntrevista = avisoDelFiltro(r.datos) || avisoEntrevista;
      avisar(TE.guardada);
      await cargarEntrevista();
    });
    cont.append(f);
  });
  cont.append(abrir);
  if (borradores.get("contado")) abrir.click();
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
