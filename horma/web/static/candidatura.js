// Pantalla de una candidatura (RF-3.8 a RF-3.10): CV y carta para revisar, editar y aprobar; después, el
// seguimiento. Todo texto (incluido el que escribió el modelo) se pinta con textContent.
const ID = Number(location.pathname.split("/").pop());
const EJEMPLO = new URLSearchParams(location.search).has("ejemplo");   // RF-17.16c: fija y en solo lectura
const CANALES = [["correo", "Correo"], ["web", "Web de la empresa"], ["linkedin", "LinkedIn"], ["otro", "Otro"]];
const NOMBRE_ESTADO = { borrador: "Borrador", aprobada: "Aprobada", enviada: "Enviada", entrevista: "Entrevista", cerrada: "Cerrada" };   // historial: los estados internos
const DOCUMENTOS = { cv: "CV", carta: "Carta", oferta: "Oferta" };
let c = null;
let temporizador = null;
let avance = 0;   // % de la tarea que prepara el CV y la carta (RF-8.7)
let barraPrep = null;   // su barra, que se conserva entre repintados

function boton(texto, alClic, clase) {
  const b = nodo("button", texto, clase);
  b.type = "button";
  b.addEventListener("click", alClic);
  return b;
}

async function accion(ruta, cuerpo, ok) {
  const r = await api(ruta, { metodo: "POST", cuerpo: cuerpo || {} });
  if (!r.ok) {
    avisar(r.motivo, true);
    return false;
  }
  avisar(ok || "Hecho.");
  await cargar();
  return true;
}

// --- cabecera -----------------------------------------------------------------------------------
function cabecera() {
  const s = nodo("section");
  s.append(nodo("h2", c.oferta.titulo || "Oferta sin título"));
  s.append(nodo("p", c.oferta.empresa || "Empresa sin indicar", "suave"));
  const estado = estadoVisible(c.estado, c.preparacion, c.espera);
  if (estado !== "Preparando") s.append(nodo("span", estado, "estado bien"));   // mientras prepara, ya lo dice la barra
  if (c.estado === "cerrada" && c.motivo_cierre) s.append(nodo("span", `Motivo: ${MOTIVOS_CIERRE[c.motivo_cierre] || c.motivo_cierre}`, "estado apagado"));
  const fila = nodo("div", null, "fila");
  fila.append(boton("Ver oferta original", () => verOriginal(c.oferta.id), "secundario"));   // RF-8.3
  s.append(fila);
  return s;
}

// --- «Revisa esto»: una sola lista con lo que la oferta pide y no consta, y los avisos -----------------------------------
// «Revisa esto» en tres grupos (RF-10.13): No consta en tu CV, Revisa y Dato dudoso. Un grupo vacío no sale, y sin
// nada que revisar no hay panel. Las candidaturas antiguas, sin `tipo`, se ven en «Revisa».
function grupoAvisos(titulo, hijos) {
  const g = nodo("div", null, "grupo-avisos");
  g.append(nodo("h4", titulo, "etiqueta-mono"));
  const ul = nodo("ul", null, "lista");
  ul.append(...hijos);
  g.append(ul);
  return g;
}

function avisoItem(a) {
  const li = nodo("li", null, "tarjeta alerta");
  li.append(nodo("strong", DOCUMENTOS[a.documento] || a.documento));
  if (a.frase) li.append(nodo("blockquote", a.frase));
  li.append(nodo("p", a.mensaje));
  return li;
}

// «Dato dudoso»: una sola tarjeta. La explicación sale una vez y debajo, cada frase con su documento.
function grupoDudoso(items) {
  const li = nodo("li", null, "tarjeta alerta");
  li.append(nodo("p", items[0].mensaje));
  const ul = nodo("ul", null, "lista");
  ul.append(...items.map((a) => {
    const f = nodo("li");
    f.append(nodo("strong", `${DOCUMENTOS[a.documento] || a.documento}: `), a.frase || "");
    return f;
  }));
  li.append(ul);
  return grupoAvisos("Dato dudoso", [li]);
}

// Eliminatorios (RF-13.22): arriba, antes de «Revisa esto». Avisan y no frenan nada.
function eliminatorios() {
  const s = nodo("section", null, "panel");
  const lista = c.eliminatorios || [];
  if (!lista.length) { s.hidden = true; return s; }
  s.append(nodo("h3", "Requisitos que pueden descartarte", "subtitulo"));
  const ul = nodo("ul", null, "lista lista-compacta");
  ul.append(...lista.map((e) => nodo("li", e.mensaje, "tarjeta alerta")));
  s.append(ul);
  return s;
}

// Aviso arriba cuando la oferta se preparó sin su texto completo (RF-13.36c).
function avisoTextoParcial() {
  const s = nodo("section", null, "panel");
  if (!c.texto_parcial) { s.hidden = true; return s; }
  s.append(nodo("p", c.texto_parcial === "sin_texto" ? TEXTOS.avisoSinTexto : TEXTOS.avisoExtracto, "tarjeta alerta"));
  return s;
}

// «Cómo lo leerán» (RF-13.18): tres líneas, una por lector. Las de la IA y la persona dicen «Leído antes de tus
// cambios» cuando ella editó después (RF-13.19).
function lineaLector(titulo, queEs, texto, estado, extra, leidoAntes, nota) {
  const f = nodo("div", null, "linea-lector");
  const h = nodo("h4", titulo, "etiqueta-mono");
  h.append(nodo("span", null, "explicacion"));
  h.lastChild.append(...ayuda(titulo, queEs, `lector-${titulo.split(" ")[0]}`));   // la explicación, en la ayuda «?» (RF-6.7b)
  f.append(h);
  f.append(nodo("p", texto, estado === "falla" ? "titulo-lector alerta" : "titulo-lector"));
  if (leidoAntes) f.append(nodo("p", TEXTOS.leidoAntes, "suave"));
  if (nota) f.append(nodo("p", nota, "suave"));
  if (extra.length) {
    const ul = nodo("ul", null, "lista");
    ul.append(...extra.map((t) => nodo("li", t)));
    f.append(ul);
  }
  return f;
}

function comoLoLeeran() {
  const s = nodo("section", null, "panel");
  const k = c.como_lo_leeran;
  if (!k) { s.hidden = true; return s; }
  s.append(nodo("h3", "Cómo lo leerán", "subtitulo"));
  const filas = nodo("div", null, "lineas-lector");
  filas.append(lineaLector("Programas de selección", TEXTOS.lectorPrograma, k.programas.texto, k.programas.estado,
    [...k.programas.fallos.map((x) => `${x.documento === "carta" ? "Carta: " : ""}${x.texto}`), ...k.programas.notas], false,
    k.programas.con_cambios ? TEXTOS.comprobadoConCambios : null));
  if (k.ia) {
    filas.append(lineaLector("IA de selección", TEXTOS.lectorIa, k.ia.texto, "bien",
      k.ia.faltan.map((x) => `${x.criterio}: ${x.en_perfil ? TEXTOS.constaEnPerfil : TEXTOS.noConstaEnPerfil}`),
      k.ia.leido_antes));
  }
  if (k.persona) {
    filas.append(lineaLector("Persona de selección", TEXTOS.lectorPersona, k.persona.texto, "bien", k.persona.mejoras, k.persona.leido_antes));
  }
  s.append(filas);
  // «Volver a leer» (D-314): la IA y la persona leen el texto editado, solo al pulsarlo.
  if (c.estado === "borrador" && k.programas.con_cambios) {
    const fila = nodo("div", null, "fila");
    const b = boton(c.releyendo ? TEXTOS.releyendo : TEXTOS.releer,
      () => accion(`/api/candidaturas/${ID}/releer`, {}, TEXTOS.releyendo), "secundario");
    b.disabled = !!c.releyendo;
    fila.append(b);
    s.append(fila);
  }
  return s;
}

function revisaEsto() {
  const s = nodo("section", null, "panel");
  const hayAlgo = c.huecos.length > 0 || c.avisos.length > 0;
  if (!hayAlgo && c.preparacion !== "pendiente_de_ti") { s.hidden = true; return s; }
  s.append(nodo("h3", "Revisa esto", "subtitulo"));
  if (!hayAlgo) {
    s.append(nodo("p", TEXTOS.revisaFalta, "tarjeta alerta"));
    return s;
  }
  const de = (tipo) => c.avisos.filter((a) => (a.tipo || "revisa") === tipo);
  if (c.huecos.length) {
    const li = nodo("li", null, "tarjeta");
    li.append(nodo("strong", textoNoConstaVarios(c.huecos.map((h) => h.requisito))));
    const propuesta = c.huecos.find((h) => h.propuesta)?.propuesta;
    if (propuesta) li.append(nodo("p", propuesta, "suave"));
    if (c.huecos.length > 1) {   // la lista entera, sin recortar, para quien quiera verla
      const d = nodo("details", null, "seccion-plegable");
      d.append(nodo("summary", `Ver los ${c.huecos.length} requisitos`));
      const todos = nodo("ul", null, "lista");
      todos.append(...c.huecos.map((h) => nodo("li", h.requisito)));
      d.append(todos);
      li.append(d);
    }
    s.append(grupoAvisos("No consta en tu CV", [li]));
  }
  if (de("revisa").length) s.append(grupoAvisos("Revisa", de("revisa").map(avisoItem)));
  if (de("dudoso").length) s.append(grupoDudoso(de("dudoso")));
  return s;
}

// --- documentos (CV y carta) --------------------------------------------------------------------
function documento(titulo, clave) {
  const s = nodo("section");
  s.append(nodo("h3", titulo, "subtitulo"));
  const hoja = clave === "carta_contenido" ? cartaBonita(c[clave]) : cvBonito(c[clave]);
  s.append(hoja);
  if (c.nombre_en_pdf?.[clave]) s.append(nodo("p", TEXTOS.entidad.enPdf, "suave"));
  if (c.estado === "borrador" && !EJEMPLO) {
    const acciones = nodo("div", null, "fila");
    const editar = boton("Editar", () => {
      acciones.hidden = true;
      hoja.hidden = true;
      const f = nodo("form", null, "editor");
      const editor = editorConFormato(c[clave], clave === "carta_contenido" ? "carta" : "cv", `Texto de ${titulo}`);   // RF-13.28
      const cancelar = boton("Cancelar", () => { f.remove(); hoja.hidden = false; acciones.hidden = false; }, "secundario");
      const fila = nodo("div", null, "fila");
      fila.append(nodo("button", "Guardar"), cancelar);
      f.append(editor.caja, nodo("p", TEXTOS.editaDocumento, "suave"), fila);
      f.addEventListener("submit", async (e) => {
        e.preventDefault();
        const texto = editor.valor();
        if (!texto.trim()) return avisar("El texto no puede quedar vacío.", true);
        const r = await api(`/api/candidaturas/${ID}`, { metodo: "PATCH", cuerpo: { [clave]: texto } });
        if (!r.ok) return avisar(r.motivo, true);
        avisar(r.datos.nombre_cambiado ? `Guardado. ${TEXTOS.entidad.escrito}` : "Guardado.");
        await cargar();
      });
      s.append(f);
      editor.area.focus();
    }, "secundario");
    acciones.append(editar);
    s.append(acciones);
  }
  return s;
}

// --- botones según el estado --------------------------------------------------------------------
let disenoElegido = null;   // el diseño del PDF (RF-13.26): lo da el selector y Horma recuerda el último
const conDiseno = (ruta) => `/api/candidaturas/${ID}/${ruta}${disenoElegido ? `?diseno=${encodeURIComponent(disenoElegido)}` : ""}`;

// «Ver cómo quedaría» (RF-13.26c): el PDF de hoy con el diseño elegido, en otra pestaña y sin aprobar ni guardar nada.
// Sale antes de aprobar y también después, junto al selector de diseño y la descarga.
function vistasPrevias() {
  const previas = [["Ver cómo quedaría el CV", "cv"], ["Ver cómo quedaría la carta", "carta"]].map(([texto, cual]) => {
    const a = nodo("a", texto, "boton secundario");
    a.target = "_blank";
    a.rel = "noopener";
    a.dataset.cual = cual;
    return a;
  });
  const apuntar = () => previas.forEach((a) => {
    a.href = `/api/candidaturas/${ID}/vista-previa/${a.dataset.cual}.pdf${disenoElegido ? `?diseno=${encodeURIComponent(disenoElegido)}` : ""}`;
  });
  apuntar();
  return { enlaces: c.carta_contenido && c.carta_contenido.trim() ? previas : [previas[0]], apuntar };
}

function descargas() {
  const s = nodo("div");
  const previas = vistasPrevias();
  const selector = selectorDiseno((clave) => {
    disenoElegido = clave;
    previas.apuntar();
    enlaces.forEach((a, i) => { a.href = conDiseno(RUTAS[i]); });
  });
  const RUTAS = ["cv.pdf", "carta.pdf"];
  const fila = nodo("div", null, "fila");
  const enlaces = [["Descargar CV (PDF)", RUTAS[0]], ["Descargar carta (PDF)", RUTAS[1]]].map(([texto, ruta]) => {
    const a = nodo("a", texto, "boton secundario");
    a.href = conDiseno(ruta);
    a.setAttribute("download", "");   // el nombre lo pone el servidor: tipo, puesto y empresa
    fila.append(a);
    return a;
  });
  fila.append(...previas.enlaces);
  s.append(selector.caja, fila);
  return s;
}

// «Aprobar y descargar»: aprobar cuenta como haber revisado los avisos; después salen los dos PDF.
async function aprobarYDescargar() {
  const diseno = disenoElegido;
  if (!(await accion(`/api/candidaturas/${ID}/aprobar`, diseno ? { diseno } : {}, "Candidatura aprobada."))) return;
  disenoElegido = diseno;
  for (const ruta of ["cv.pdf", "carta.pdf"]) {
    const a = nodo("a");
    a.href = conDiseno(ruta);
    a.setAttribute("download", "");   // el nombre lo pone el servidor: tipo, puesto y empresa
    document.body.append(a);
    a.click();
    a.remove();
  }
}

function aprobar() {
  const s = nodo("section", null, "panel");
  s.append(nodo("p", "Puedes aprobar aunque queden avisos: al aprobar, se dan por revisados.", "suave"));
  const previas = vistasPrevias();
  s.append(selectorDiseno((clave) => { disenoElegido = clave; previas.apuntar(); }).caja);
  const fila = nodo("div", null, "fila");
  fila.append(...previas.enlaces);
  fila.append(boton("Aprobar y descargar", aprobarYDescargar, "primario"));
  s.append(fila);
  return s;
}

function formularioEnviada() {
  const f = nodo("form", null, "editor tarjeta");
  f.append(nodo("h3", "Cuando la hayas enviado", "subtitulo"));
  const sel = nodo("select");
  const vacio = nodo("option", "Sin indicar");
  vacio.value = "";
  sel.append(vacio);
  for (const [valor, texto] of CANALES) {
    const o = nodo("option", texto);
    o.value = valor;
    sel.append(o);
  }
  const otro = nodo("input");
  otro.type = "text";
  otro.maxLength = 60;
  const campoOtro = campo("¿Cuál?", otro);
  campoOtro.hidden = true;
  sel.addEventListener("change", () => { campoOtro.hidden = sel.value !== "otro"; });
  f.append(campo("Canal (opcional)", sel), campoOtro, nodo("button", "Marcar como enviada"));
  f.addEventListener("submit", (e) => {
    e.preventDefault();
    accion(`/api/candidaturas/${ID}/enviada`, {
      canal: sel.value || null, canal_otro: sel.value === "otro" ? otro.value.trim() || null : null,
    }, "Marcada como enviada.");
  });
  return f;
}

// Dos botones, solo los que son legales: «piden información» no cambia nada (P15).
// «Estado» (RF-10.17): qué ha pasado con la candidatura después de enviarla.
function respuestas() {
  const s = nodo("section");
  s.append(nodo("h3", "Estado", "subtitulo"));
  const fila = nodo("div", null, "fila");
  if (c.estado === "enviada") {
    fila.append(boton("Me han llamado", () => accion(`/api/candidaturas/${ID}/entrevista`, {}, "Pasada a entrevista.")));
  }
  fila.append(boton("Me han contratado", async () => {
    if (await accion(`/api/candidaturas/${ID}/cerrar`, { motivo: "contratada" }, "Candidatura cerrada: te han contratado.")) {
      $("contratada-texto").textContent = TEXTOS.contratada;
      $("ventana-contratada").showModal();
    }
  }));
  fila.append(boton("Me han rechazado", () => accion(`/api/candidaturas/${ID}/cerrar`, { motivo: "rechazo" }, "Candidatura cerrada."), "secundario"));
  s.append(fila);
  return s;
}
$("contratada-cerrar").addEventListener("click", () => $("ventana-contratada").close());

function formularioCerrar() {
  const f = nodo("form", null, "editor tarjeta");
  f.append(nodo("h3", "Cerrar candidatura", "subtitulo"));
  const sel = nodo("select");
  for (const [valor, texto] of MOTIVOS_PREGUNTA) {
    const o = nodo("option", texto);
    o.value = valor;
    sel.append(o);
  }
  f.append(campo("Motivo", sel), nodo("button", "Dar por cerrada", "secundario ancho-propio"));
  f.addEventListener("submit", (e) => {
    e.preventDefault();
    accion(`/api/candidaturas/${ID}/cerrar`, { motivo: sel.value }, "Candidatura cerrada.");
  });
  return f;
}

// --- historial ----------------------------------------------------------------------------------
function historial() {
  const s = nodo("details", null, "leer");
  s.append(nodo("summary", "Historial"));
  const ul = nodo("ul");
  for (const e of c.eventos) {
    const cambio = `${NOMBRE_ESTADO[e.de] || "Inicio"} → ${NOMBRE_ESTADO[e.a] || e.a}${e.motivo ? ` (${e.motivo})` : ""}${e.canal ? ` · ${e.canal}` : ""}`;
    const texto = e.origen === "correo" ? e.motivo : cambio;   // un correo no cambia el estado
    ul.append(nodo("li", `${fecha(e.creado_en)} · ${texto}`));
  }
  if (!c.eventos.length) ul.append(nodo("li", "Sin movimientos todavía."));
  s.append(ul);
  return s;
}

// --- borrador de una versión anterior del perfil (RF-5.1f) ---------------------------------------
// También cuando hay respuestas nuevas de su entrevista (RF-16.26): mismo botón, otro motivo.
function avisoDesfasada(respuestasNuevas = false) {
  const d = nodo("div", null, "panel");
  d.append(nodo("p", respuestasNuevas ? "Tienes respuestas nuevas de tu entrevista" : "Preparada con una versión anterior de tu perfil", "alerta"));
  d.append(nodo("p", respuestasNuevas
    ? "Puedes aprobarla igualmente. Si prefieres que use tus respuestas nuevas, vuelve a prepararla."
    : "Puedes aprobarla igualmente. Si prefieres que use tu perfil actual, vuelve a prepararla.", "suave"));
  const fila = nodo("div", null, "fila");
  const volver = boton("Volver a preparar", () => {
    volver.hidden = true;
    const conf = nodo("div", null, "fila");
    conf.append(
      nodo("span", "Se perderá lo que hayas editado en este borrador."),
      boton("Sí, volver a preparar", () => accion(`/api/candidaturas/${ID}/reintentar`, {}, "Preparando de nuevo…"), "secundario"),
      boton("Cancelar", () => { conf.remove(); volver.hidden = false; }, "secundario"),
    );
    d.append(conf);
  }, "secundario");
  fila.append(volver);
  d.append(fila);
  return d;
}

// --- borrar esta candidatura (RF-15.14) -------------------------------------------------------------
function borrarEsta() {
  const caja = nodo("div", null, "fila");
  const abrir = boton("Borrar esta candidatura", () => {
    abrir.hidden = true;
    caja.append(
      nodo("span", "Se borra con su CV, su carta y su historial. No se puede deshacer."),
      boton("Sí, borrar", async () => {
        const r = await api(`/api/candidaturas/${ID}`, { metodo: "DELETE" });
        if (r.ok) location.href = "/candidaturas";
        else avisar(r.motivo, true);
      }, "secundario peligro"),
      boton("Cancelar", () => { while (caja.children.length > 1) caja.lastChild.remove(); abrir.hidden = false; }, "secundario"),
    );
  }, "secundario");
  caja.append(abrir);
  const bloque = nodo("div");
  bloque.append(caja, nodo("p", "Dar por cerrada la guarda en «Cerrada»; borrarla la quita de Horma.", "suave"));
  return bloque;
}

// --- pintar -------------------------------------------------------------------------------------
function pintar() {
  const partes = [cabecera()];
  if (c.preparacion !== "en_curso" && barraPrep) {   // terminó: la próxima preparación empieza de cero
    barraPrep.quitar();
    barraPrep = null;
    avance = 0;
  }
  if (c.estado === "borrador" && c.preparacion === "en_espera") {
    partes.push(bloqueEnEspera(c, async () => {
      const r = await api(`/api/candidaturas/${ID}`);
      if (r.estado === 404) location.href = "/candidaturas";   // la ha quitado
      else await cargar();
    }));
    $("candidatura").replaceChildren(...partes);
    return;
  }
  if (c.preparacion === "en_curso") {
    const caja = nodo("div");
    // la misma barra en cada repintado: así sigue rellenándose en vez de empezar de cero (RF-10.8c)
    if (!barraPrep) barraPrep = barraAvance(caja, "Preparando tu CV y tu carta", false, DURACION_TIPICA_S.candidatura);
    else caja.append(barraPrep.caja);
    barraPrep.poner(avance);
    partes.push(caja,nodo("p", "Horma está preparando el CV y la carta… puede tardar un minuto.", "suave"));
  } else if (c.preparacion === "error") {
    partes.push(nodo("p", c.motivo_error || "No se pudo preparar esta candidatura.", "alerta"));
    partes.push(boton("Reintentar", () => accion(`/api/candidaturas/${ID}/reintentar`, {}, "Preparando de nuevo…")));
  } else {
    if (c.desfasada) partes.push(avisoDesfasada());
    else if (c.respuestas_nuevas) partes.push(avisoDesfasada(true));
    partes.push(avisoTextoParcial(), eliminatorios(), comoLoLeeran(), revisaEsto(), documento("CV adaptado", "cv_contenido"),
      documento("Carta de presentación", "carta_contenido"), citas());
    if (c.estado === "borrador") partes.push(aprobar());
    else if (c.estado !== "cerrada") partes.push(descargas());
    if (c.estado === "aprobada") partes.push(formularioEnviada());
    if ((c.estado === "enviada" || c.estado === "entrevista") && c.enviada_en) {
      const canal = c.canal === "otro" ? c.canal_otro || "otro canal" : c.canal;
      partes.push(nodo("p", `Enviada el ${fecha(c.enviada_en)}${canal ? ` por ${canal}` : ""}.`, "suave"));
    }
    if (c.estado === "enviada" || c.estado === "entrevista") partes.push(respuestas());
    if (c.estado !== "cerrada") partes.push(formularioCerrar());
  }
  partes.push(historial(), borrarEsta());
  $("candidatura").replaceChildren(...partes);
}

async function cargar() {
  clearTimeout(temporizador);
  const r = await api(`/api/candidaturas/${ID}`);
  if (!r.ok) {
    if (c && c.preparacion === "en_curso") {   // un fallo suelto del sondeo (red, pestaña en segundo plano) no corta el seguimiento
      temporizador = setTimeout(cargar, 3000);
      return;
    }
    return avisar(r.motivo, true);
  }
  c = r.datos;
  if (c.preparacion === "en_espera") await leerUso();   // decide el texto y si ya se puede «Preparar»
  if (c.preparacion === "en_curso") {   // la barra retoma su punto aunque se haya vuelto a la pantalla (RF-8.7b)
    const t = await api("/api/tareas/activas?tipo=candidatura");
    const mia = t.ok ? t.datos.tareas.find((x) => x.entidad_id === ID) : null;
    avance = mia ? Math.max(avance, mia.progreso) : avance;
  }
  pintar();
  if (c.preparacion === "en_curso" || c.releyendo) temporizador = setTimeout(cargar, 3000);
}

// «De dónde sale cada línea» (RF-17.16d, D-317): apartado propio y plegado, fuera del CV y de la carta. Solo las
// líneas que siguen en el texto: lo que ella reescribe ya no tiene cita.
function citas() {
  const s = nodo("section", null, "panel");
  s.append(nodo("h3", TEXTOS.citasTitulo, "subtitulo"));
  const d = nodo("details", null, "seccion-plegable");
  d.append(nodo("summary", TEXTOS.citasVer));
  const llano = (t) => (t || "").replace(/[*_#]/g, "");
  let hay = false;
  for (const [titulo, traza, texto] of [["CV", c.cv_traza, c.cv_contenido], ["Carta", c.carta_traza, c.carta_contenido]]) {
    const vigentes = (traza || []).filter((t) => llano(texto).includes(llano(t.frase)));
    const vistas = [...new Map(vigentes.map((t) => [t.frase, t])).values()];   // la línea repetida, una vez
    if (!vistas.length) continue;
    hay = true;
    d.append(grupoAvisos(titulo, vistas.map((t) => {
      const li = nodo("li", null, "tarjeta");
      li.append(nodo("div", t.frase));
      const fuentes = t.fragmentos && t.fragmentos.length ? t.fragmentos : [t.fragmento];
      li.append(...fuentes.map((f) => nodo("blockquote", f, "suave")));
      return li;
    })));
  }
  s.hidden = !hay;
  s.append(d);
  return s;
}

// La candidatura de ejemplo (RF-17.16c): un archivo fijo; no llama a la API ni se puede tocar.
async function pintarEjemplo() {
  const r = await fetch("/static/ejemplo/candidatura.json");
  if (!r.ok) return avisar("No hemos podido abrir el ejemplo.", true);
  c = await r.json();
  const marca = nodo("section", null, "panel");
  marca.append(nodo("p", TEXTOS.ejemploAviso));
  const cabeza = nodo("section");
  cabeza.append(marca, nodo("h2", c.oferta.titulo),
    nodo("p", c.oferta.empresa, "suave"));
  $("candidatura").replaceChildren(cabeza, revisaEsto(), documento("CV adaptado", "cv_contenido"),
    documento("Carta de presentación", "carta_contenido"), citas());
}

// al volver a la pestaña mientras se prepara, se consulta al momento (en segundo plano el navegador frena los temporizadores)
document.addEventListener("visibilitychange", () => {
  if (!document.hidden && c && c.preparacion === "en_curso") cargar();
});

(async () => {
  if (!(await arrancar("/candidaturas"))) return;
  await (EJEMPLO ? pintarEjemplo() : cargar());
})();
