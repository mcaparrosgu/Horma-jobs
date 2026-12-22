// Pantalla de perfil (RF-10.5): Por resolver, Tu perfil, Tu CV completo, Documentos subidos y Cómo escribes.
const CAMPOS = {
  experiencias: [["puesto", "Puesto"], ["empresa", "Empresa"], ["inicio", "Inicio (MM-AAAA)"], ["fin", "Fin (MM-AAAA o «actual»)"],
                 ["descripcion", "Descripción"]],
  formacion: [["titulo", "Título"], ["centro", "Centro"], ["inicio", "Inicio (MM-AAAA)"], ["fin", "Fin (MM-AAAA)"]],
  idiomas: [["nivel", "Nivel (B2, nativo…)"]],
  habilidades: [["nombre", "Habilidad"]],
  proyectos: [["nombre", "Proyecto"], ["descripcion", "Descripción"], ["fecha", "Fecha (MM-AAAA)"]],
  certificaciones: [["nombre", "Certificación"], ["entidad", "Entidad"], ["fecha", "Fecha (MM-AAAA)"]],
  actividades: [["descripcion", "Actividad"], ["inicio", "Inicio (MM-AAAA o AAAA)"], ["fin", "Fin (MM-AAAA, AAAA o «actual»)"]],
  otros: [["valor", "Dato"]],
  titular: [["valor", "Titular"]],
  resumen: [["valor", "Resumen"]],
};
// Si la pregunta es sobre un detalle («experiencias.Hotel Marina.fechas»), solo se piden esos campos.
const DETALLES = { fechas: ["inicio", "fin"], nivel: ["nivel"] };
const SECCIONES = [["titular", "Titular"], ["resumen", "Resumen"], ["experiencias", "Experiencia"],
                   ["formacion", "Formación"], ["certificaciones", "Cursos y certificados"], ["idiomas", "Idiomas"],
                   ["habilidades", "Habilidades"], ["proyectos", "Proyectos"],
                   ["actividades", "Otras actividades"], ["otros", "Otros datos"]];
// Secciones que siempre se muestran (aunque estén vacías) con su ayuda y un botón para añadir (RF-5.1c).
const AYUDA = {
  actividades: "Voluntariado, cuidados, viajes, excedencias… lo que hiciste entre trabajos o estudios. Cubre los huecos del CV. Por ejemplo: «Voluntariado en el banco de alimentos (2019-2020)».",
  proyectos: "Trabajos o iniciativas con nombre propio. Por ejemplo: «Web de reservas para el restaurante familiar (2024)», «TFG: app de turnos».",
  certificaciones: "Acreditaciones, certificados y cursos cortos. Por ejemplo: «Manipulador de alimentos», «Carné de carretillero», «Cambridge B2 First».",
  otros: "Lo útil que no cabe en otra sección. Por ejemplo: «Voluntariado en el banco de alimentos», «Carné de conducir B», «Disponibilidad para viajar».",
};
const MOTIVOS = { falta: "Falta", ambiguo: "Una duda", contradiccion: "Contradicción entre CV" };
let idiomasValidos = [];
let perfilActual = null;
let maestroActual = "";
let temporizador = null;
let avisosActuales = [];   // los avisos de «Tu perfil» (RF-20.12)
let leyendo = false;   // ya se enseñó la barra «Estamos leyendo tu CV»
let barraLectura = null;   // esa barra, que se conserva entre consultas
let subiendoLote = false;   // hay un lote en camino: la barra no se quita aunque aún no haya tarea (RF-10.18h)
let notaLote = "";
const CLAVE_REHACIENDO = "horma:perfil-rehaciendo";   // borró un CV: la barra dice «Actualizando», no «leyendo»; sobrevive a cambiar de pestaña   // el resultado del lote, que sale junto al «Listo» (RF-10.18i)

const CAMPOS_FECHA = ["inicio", "fin", "fecha"];
const periodoVisto = (d) => [d.inicio, d.fin].filter(Boolean).map(fechaVista).join(" – ");

function resumenDe(campoNombre, d) {
  if (campoNombre === "experiencias") {
    return [d.puesto, d.empresa, periodoVisto(d)].filter(Boolean).join(" · ");
  }
  if (campoNombre === "formacion") return [d.titulo, d.centro, periodoVisto(d)].filter(Boolean).join(" · ");
  if (campoNombre === "idiomas") return [nombreIdioma(d.idioma), d.nivel].filter((x) => x && x !== "—").join(" · ");
  if (campoNombre === "habilidades") return d.nombre;
  if (campoNombre === "proyectos") return [d.nombre, fechaVista(d.fecha)].filter(Boolean).join(" · ") + (d.descripcion ? ` — ${d.descripcion}` : "");
  if (campoNombre === "certificaciones") return [d.nombre, d.entidad, fechaVista(d.fecha)].filter(Boolean).join(" · ");
  if (campoNombre === "actividades") return [d.descripcion, periodoVisto(d)].filter(Boolean).join(" · ");
  return d.valor;
}

function origenDe(d) {
  if (!d.origen) return "";
  if (d.origen.fuente === "usuaria") return "Lo escribiste tú";
  return `Del CV: «${d.origen.fragmento}»`;
}

// Formulario con un campo por dato; devuelve el objeto a enviar o null si está todo vacío.
function formularioDato(campoNombre, inicial, alEnviar, alCancelar, textoBoton, extra = {}) {
  const f = nodo("form", null, "editor");
  const entradas = {};
  let idioma = null;
  if (campoNombre === "idiomas" && !extra.idiomaFijo) {
    idioma = nodo("select");
    for (const v of idiomasValidos) {
      const o = nodo("option", nombreIdioma(v));
      o.value = v;
      idioma.append(o);
    }
    if (inicial.idioma) idioma.value = inicial.idioma;
    f.append(campo("Idioma", idioma));
  }
  for (const [clave, rotulo] of CAMPOS[campoNombre]) {
    if (extra.solo && !extra.solo.includes(clave)) continue;
    // Los textos largos (descripción, resumen…) van en un cuadro que crece con lo que se escribe.
    const largo = clave === "descripcion" || (clave === "valor" && ["resumen", "otros"].includes(campoNombre));
    const i = nodo(largo ? "textarea" : "input");
    if (!largo) i.type = "text";
    i.maxLength = largo ? 2000 : 300;
    i.value = CAMPOS_FECHA.includes(clave) ? fechaVista(inicial[clave]) : inicial[clave] || "";
    entradas[clave] = i;
    f.append(campo(rotulo, i));
    if (extra.sugerencias?.length && clave === (extra.solo?.[0] ?? CAMPOS[campoNombre][0][0])) {   // opciones pulsables: rellenan el campo
      const caja = nodo("div", null, "fila");
      for (const s of extra.sugerencias) {
        const b = nodo("button", s, "secundario");
        b.type = "button";
        b.addEventListener("click", () => { i.value = s; i.focus(); });
        caja.append(b);
      }
      f.append(caja);
    }
  }
  const fila = nodo("div", null, "fila");
  fila.append(nodo("button", textoBoton || "Guardar"));
  if (alCancelar) {
    const c = nodo("button", "Cancelar", "secundario");
    c.type = "button";
    c.addEventListener("click", alCancelar);
    fila.append(c);
  }
  f.append(fila);
  f.addEventListener("submit", (e) => {
    e.preventDefault();
    const dato = {};
    for (const [clave, i] of Object.entries(entradas)) {
      const v = i.value.trim();
      dato[clave] = v ? (CAMPOS_FECHA.includes(clave) ? fechaGuardada(v) : v) : null;
    }
    if (idioma) dato.idioma = idioma.value;
    else if (extra.idiomaFijo) dato.idioma = extra.idiomaFijo;
    alEnviar(dato);
  });
  return f;
}

const NOMBRES_SECCION = { ...Object.fromEntries(SECCIONES), genero_puestos: "Género de los puestos" };

// El aviso de dato personal quitado se queda a la vista, pegado al borde inferior, hasta que ella lo cierra.
function mostrarAvisoDato() {
  const caja = $("aviso-dato");
  caja.replaceChildren(nodo("strong", TEXTOS.datoPersonalTitulo), nodo("p", TEXTOS.datoPersonalMotivo));
  const cerrar = nodo("button", TEXTOS.datoPersonalCerrar, "secundario");
  cerrar.type = "button";
  cerrar.addEventListener("click", () => { caja.hidden = true; });
  caja.append(cerrar);
  caja.hidden = false;
  cerrar.focus();
}

async function cambiarPerfil(ruta, metodo, cuerpo) {
  avisar("Guardando…");
  const r = await api(ruta, { metodo, cuerpo });
  if (!r.ok) {
    avisar(r.motivo, true);
    return;
  }
  const c = r.datos.cambio;   // qué ha cambiado y dónde (RF-10.14e)
  const donde = c ? ` Actualizado en ${NOMBRES_SECCION[c.campo] || c.campo}: ${c.valor}.` : "";
  avisar(`Hecho: perfil actualizado.${donde}`);
  if (r.datos.aviso) mostrarAvisoDato();
  if (r.datos.nombre_cambiado) avisar(TEXTOS.entidad.escrito);
  if (r.datos.copias_sin_abrir) avisar(TEXTOS.entidad.sinAbrir(r.datos.copias_sin_abrir), true);
  await cargarPerfil();
}

// Su nombre y su contacto (RF-13.24, RF-15.3): salen arriba en sus CV y cartas. Se guarda aparte del perfil y la IA no lo ve.
const CAMPOS_CONTACTO = [["nombre", "Tu nombre", "text", "name"], ["correo", "Correo", "email", "email"], ["telefono", "Teléfono", "tel", "tel"],
  ["ciudad", "Ciudad", "text", "address-level2"], ["linkedin", "LinkedIn (opcional)", "url", "url"]];

function filaContacto(contacto) {
  const caja = nodo("div", null, "contacto");
  const fila = nodo("div", null, "fila");
  const texto = nodo("p", null, "dato");
  texto.append(nodo("strong", "Tu nombre y contacto: "));
  const puesto = CAMPOS_CONTACTO.map(([k]) => contacto[k]).filter(Boolean);
  texto.append(puesto.length ? puesto.join(" · ") : "aún sin escribir");
  if (!puesto.length) texto.className = "suave";
  fila.append(texto);
  const abrir = nodo("button", puesto.length ? "Modificar" : "Añadir nombre y contacto", "secundario");
  abrir.type = "button";
  abrir.addEventListener("click", () => {
    abrir.hidden = true;
    const f = nodo("form", null, "editor");
    const entradas = {};
    for (const [clave, rotulo, tipo, auto] of CAMPOS_CONTACTO) {
      const i = nodo("input");
      i.type = tipo;
      i.maxLength = clave === "linkedin" ? 200 : 120;
      i.autocomplete = auto;
      i.value = contacto[clave] || "";
      entradas[clave] = i;
      f.append(campo(rotulo, i));
    }
    const botones = nodo("div", null, "fila");
    botones.append(nodo("button", "Guardar"));
    const cancelar = nodo("button", "Cancelar", "secundario");
    cancelar.type = "button";
    cancelar.addEventListener("click", () => { f.remove(); abrir.hidden = false; });
    botones.append(cancelar);
    f.append(botones);
    f.addEventListener("submit", async (e) => {
      e.preventDefault();
      avisar("Guardando…");
      const cuerpo = Object.fromEntries(Object.entries(entradas).map(([k, i]) => [k, i.value.trim() || null]));
      const r = await api("/api/perfil/contacto", { metodo: "PUT", cuerpo });
      if (!r.ok) {
        avisar(r.motivo, true);
        return;
      }
      avisar("Hecho: contacto guardado.");
      await cargarPerfil();
    });
    fila.after(f);
    entradas.nombre.focus();
  });
  fila.append(abrir);
  caja.append(fila, nodo("p", "Salen arriba en tus CV y cartas. La IA no los ve.", "suave"));
  return caja;
}

// Una propuesta (RF-10.15d): información que ella añadió en una oferta y quiso revisar aquí. Puede editarla,
// colocarla en una sección o descartarla; hasta que la guarda, su perfil no cambia.
// Cada sección, con el campo donde cae el texto.
const SECCIONES_PROPUESTA = [["habilidades", "nombre"], ["experiencias", "descripcion"], ["formacion", "titulo"], ["otros", "valor"]];

function propuesta(p, i) {
  const li = nodo("li", null, "tarjeta");
  const texto = (p.opciones || [])[0] || "";
  li.append(nodo("span", TEXTOS.propuestaEtiqueta, "estado apagado"), nodo("h3", p.pregunta), nodo("p", `«${texto}»`, "dato"));
  const acciones = nodo("div", null, "fila acciones-aviso");
  const revisar = nodo("button", TEXTOS.propuestaRevisar);
  revisar.type = "button";
  revisar.addEventListener("click", () => {
    acciones.hidden = true;
    const donde = nodo("select");
    for (const [clave] of SECCIONES_PROPUESTA) {
      const o = nodo("option", NOMBRES_SECCION[clave]);
      o.value = clave;
      donde.append(o);
    }
    let f = null;
    const pintarFormulario = () => {
      const seccion = donde.value;
      const principal = SECCIONES_PROPUESTA.find(([clave]) => clave === seccion)[1];
      const nuevo = formularioDato(seccion, { [principal]: texto },
        (dato) => cambiarPerfil("/api/perfil/respuestas", "POST", { indice: i, campo: seccion, dato }),
        () => { f.remove(); acciones.hidden = false; }, TEXTOS.propuestaGuardar);
      nuevo.prepend(campo(TEXTOS.propuestaDonde, donde));
      if (f) f.replaceWith(nuevo);
      else li.insertBefore(nuevo, acciones);
      f = nuevo;
    };
    donde.addEventListener("change", pintarFormulario);
    pintarFormulario();
  });
  const descartar = nodo("button", "Descartar", "secundario");
  descartar.type = "button";
  descartar.addEventListener("click", async () => {
    const r = await api("/api/perfil/respuestas", { metodo: "POST", cuerpo: { indice: i, dato: null } });
    if (!r.ok) return avisar(r.motivo, true);
    avisar(TEXTOS.propuestaDescartada);
    await cargarPerfil();
  });
  acciones.append(revisar, descartar);
  li.append(acciones);
  return li;
}

function pregunta(p, i) {
  if (p.campo === "propuesta") return propuesta(p, i);
  const li = nodo("li", null, "tarjeta");
  li.append(nodo("span", MOTIVOS[p.motivo] || p.motivo, "estado apagado"));
  li.append(nodo("h3", p.pregunta));
  const acciones = nodo("div", null, "fila acciones-aviso");
  const responder = (dato) => cambiarPerfil("/api/perfil/respuestas", "POST", { indice: i, dato });
  const [seccion, clave = "", detalle = ""] = p.campo.split(".");
  if (seccion === "genero_puestos") {
    const abrir = nodo("button", "Responder");
    abrir.type = "button";
    abrir.addEventListener("click", () => {
      abrir.hidden = true;
      const opciones = nodo("div", null, "fila");
      for (const g of ["femenino", "masculino"]) {
        const b = nodo("button", g.charAt(0).toUpperCase() + g.slice(1), "secundario");
        b.type = "button";
        b.addEventListener("click", () => responder({ valor: g }));
        opciones.append(b);
      }
      li.insertBefore(opciones, acciones);
    });
    acciones.append(abrir);
  } else if (CAMPOS[seccion]) {
    const abrir = nodo("button", "Responder");
    abrir.type = "button";
    abrir.addEventListener("click", () => {
      abrir.hidden = true;
      const extra = { sugerencias: p.opciones || [] };
      const inicial = {};
      // Si el dato por el que se pregunta no está en el perfil (lo dejó fuera por ambiguo), hay que
      // pedirlo entero: con solo las fechas no se puede crear.
      const existe = (perfilActual?.[seccion] || []).some((x) => Object.entries(x).some(
        ([k, v]) => k !== "origen" && typeof v === "string" && v.trim().toLowerCase() === clave.trim().toLowerCase()));
      if (DETALLES[detalle] && (existe || !clave)) extra.solo = DETALLES[detalle];
      else if (DETALLES[detalle]) {
        extra.sugerencias = [];
        if (seccion === "experiencias") inicial.empresa = clave;
        if (seccion === "formacion") inicial.centro = clave;
      }
      else if (seccion === "nombre") extra.solo = ["valor"];
      if (seccion === "idiomas" && idiomasValidos.includes(clave)) extra.idiomaFijo = clave;
      const f = formularioDato(seccion, inicial, responder, () => { f.remove(); abrir.hidden = false; },
                               "Guardar respuesta", extra);
      li.insertBefore(f, acciones);
    });
    acciones.append(abrir);
  }
  const descartar = nodo("button", "Dar por visto", acciones.children.length ? "secundario" : null);
  descartar.type = "button";
  descartar.className = "boton-texto";   // un botón por fila (RF-20.11): «Dar por visto» pasa a botón de texto (D-262)
  descartar.addEventListener("click", () => responder(null));
  acciones.append(descartar);
  li.append(acciones);
  return li;
}

// Un dato cuya entidad ha pasado a «una entidad social» (RF-15.48): ella puede poner el nombre para sus PDF.
const CON_ENTIDAD = ["actividades", "experiencias", "formacion", "certificaciones"];
const ENTIDAD_NEUTRA = /una entidad social(?: \((\d+)\))?/i;
let entidadesActuales = { nombres: {}, texto: "" };

function bloqueEntidad(campoNombre, d, indice) {
  if (!CON_ENTIDAD.includes(campoNombre)) return null;
  const m = Object.entries(d).filter(([k, v]) => k !== "origen" && typeof v === "string")
    .map(([, v]) => v.match(ENTIDAD_NEUTRA)).find(Boolean);
  if (!m) return null;
  const t = TEXTOS.entidad;
  const nombre = m[1] ? entidadesActuales.nombres[m[1]] : null;
  const caja = nodo("div", null, "entidad");
  caja.append(nodo("p", nombre ? t.conNombre(nombre) : t.sinNombre, "suave"));
  const fila = nodo("div", null, "fila");
  const poner = nodo("button", nombre ? t.cambiar : t.poner, "secundario");
  poner.type = "button";
  poner.addEventListener("click", () => preguntarNombre(campoNombre, indice, nombre));
  fila.append(poner);
  if (nombre) {
    const quitar = nodo("button", t.quitar, "secundario");
    quitar.type = "button";
    quitar.addEventListener("click", () => cambiarPerfil(`/api/perfil/${campoNombre}/${indice}/entidad`, "DELETE"));
    fila.append(quitar);
  }
  caja.append(fila);
  return caja;
}

// Si al borrar ese CV se va un nombre puesto: el de un dato suyo que no lleva ningún otro (RF-15.13).
function cvSeLlevaNombre(perfil, nombres, cvId) {
  const suyos = new Set();
  const siguen = new Set();
  for (const x of Object.values(perfil || {}).flat()) {
    if (!x || typeof x !== "object") continue;
    const donde = x.origen && x.origen.cv_id === cvId ? suyos : siguen;
    for (const m of JSON.stringify(x).matchAll(/una entidad social \((\d+)\)/gi)) donde.add(m[1]);
  }
  return [...suyos].some((n) => nombres[n] && !siguen.has(n));
}

// La ventana del permiso: solo «Que salga el nombre» guarda algo; cerrar o el otro botón, nada.
function preguntarNombre(campoNombre, indice, actual) {
  const t = TEXTOS.entidad;
  const v = nodo("dialog", null, "ventana");
  v.id = "nombre-entidad";
  v.setAttribute("aria-labelledby", "nombre-entidad-titulo");
  const cab = nodo("header", null, "fila");
  const titulo = nodo("h3", t.poner, "titulo-oferta");
  titulo.id = "nombre-entidad-titulo";
  const cerrar = nodo("button", "Cerrar", "secundario");
  cerrar.type = "button";
  cerrar.addEventListener("click", () => v.close());
  cab.append(titulo, cerrar);
  const cuerpo = nodo("div", null, "ventana-cuerpo");
  const etiqueta = nodo("label", t.campo);
  const entrada = nodo("input");
  entrada.maxLength = 120;
  entrada.value = actual || "";
  etiqueta.append(entrada);
  const acciones = nodo("div", null, "fila");
  const si = nodo("button", t.si, "secundario");
  const no = nodo("button", t.no, "secundario");
  si.type = no.type = "button";
  no.addEventListener("click", () => v.close());
  si.addEventListener("click", async () => {
    const nombre = entrada.value.trim();
    if (!nombre) { avisar(t.falta, true); entrada.focus(); return; }
    v.close();
    await cambiarPerfil(`/api/perfil/${campoNombre}/${indice}/entidad`, "PUT", { nombre });
  });
  acciones.append(si, no);
  cuerpo.append(etiqueta, nodo("p", entidadesActuales.texto), acciones);
  v.append(cab, cuerpo);
  v.addEventListener("close", () => v.remove());
  document.body.append(v);
  v.showModal();
}

function dato(campoNombre, d, indice) {
  const li = nodo("li", null, "tarjeta");
  li.append(nodo("p", resumenDe(campoNombre, d), "dato"));
  const origen = origenDe(d);
  if (origen) li.append(nodo("p", origen, "suave origen"));
  const acciones = nodo("div", null, "fila");
  const editar = nodo("button", "Modificar", "secundario");
  editar.type = "button";
  editar.dataset.modificar = "1";
  const quitar = nodo("button", "Eliminar", "secundario");
  quitar.type = "button";
  const enviar = (nuevo) => cambiarPerfil("/api/perfil/datos", "PATCH",
                                          { campo: campoNombre, indice, dato: nuevo });
  editar.addEventListener("click", () => {
    acciones.hidden = true;
    const inicial = { ...d };
    const f = formularioDato(campoNombre, inicial, (nuevo) => enviar(nuevo), () => { f.remove(); acciones.hidden = false; });
    li.append(f);
  });
  quitar.addEventListener("click", () => enviar(null));
  acciones.append(editar, quitar);
  const entidad = bloqueEntidad(campoNombre, d, indice);
  if (entidad) li.append(entidad);
  li.append(acciones);
  return li;
}

function botonAnadir(clave, ul) {
  const fila = nodo("div", null, "fila");
  const abrir = nodo("button", "Añadir", "secundario");
  abrir.type = "button";
  abrir.dataset.anadir = clave;
  abrir.addEventListener("click", () => {
    abrir.hidden = true;
    const f = formularioDato(clave, {}, (nuevo) => cambiarPerfil("/api/perfil/datos", "PATCH",
                             { campo: clave, indice: null, dato: nuevo }),
                             () => { f.remove(); abrir.hidden = false; }, "Añadir");
    fila.append(f);
  });
  fila.append(abrir);
  return fila;
}

// Estas se pliegan, cerradas, con su número en el título (RF-7.5d). Lo abierto sobrevive a guardar.
const PLEGABLES = ["experiencias", "formacion", "idiomas", "habilidades", "proyectos", "certificaciones",
                   "actividades", "otros"];
const abiertas = new Set();

function seccion(titulo, hijos, clave) {
  const plegable = PLEGABLES.includes(clave);
  const s = nodo(plegable ? "details" : "section", null, plegable ? "leer seccion-plegable" : null);
  if (plegable) {
    const resumen = nodo("summary", titulo);
    resumen.append(nodo("span", String(hijos.length), "estado"));
    s.append(resumen);
    s.dataset.seccion = clave;
    s.open = abiertas.has(clave);
    s.addEventListener("toggle", () => { if (s.open) abiertas.add(clave); else abiertas.delete(clave); });
  } else {
    s.append(nodo("h3", titulo, "subtitulo"));
    s.dataset.seccion = clave;
  }
  if (AYUDA[clave]) s.append(nodo("p", AYUDA[clave], "suave"));
  const ul = nodo("ul", null, "lista");
  ul.append(...hijos);
  s.append(ul);
  if (AYUDA[clave] || clave === "experiencias" || (clave === "resumen" && !hijos.length)) s.append(botonAnadir(clave, ul));
  return s;
}

// --- Avisos y huecos (RF-9.1c, RF-9.2) ------------------------------------------------------------
// Lleva a una sección de tu perfil: la abre, se coloca en ella y, si se pide, abre su formulario de «Añadir».
function irASeccion(clave, anadir = false) {
  irAVista("tu-perfil", { foco: false });
  const s = document.querySelector(`#perfil [data-seccion="${clave}"]`);
  if (!s) { $("mi-perfil").scrollIntoView({ behavior: "smooth" }); return; }
  if (s.tagName === "DETAILS") { s.open = true; abiertas.add(clave); }
  s.scrollIntoView({ behavior: "smooth", block: "start" });
  s.tabIndex = -1;   // el foco llega al dato (RF-20.12)
  s.focus({ preventScroll: true });
  if (anadir) s.querySelector(`[data-anadir="${clave}"]`)?.click();
}

// Abre la caja «Modificar» de esa experiencia (RF-10.14k).
function corregirExperiencia(indice) {
  irASeccion("experiencias");
  document.querySelectorAll('#perfil [data-seccion="experiencias"] > ul > li')[indice]?.querySelector("[data-modificar]")?.click();
}

function corregirAviso(a) {
  if (a.seccion === "hueco") return irASeccion("actividades", true);
  if (a.seccion === "resumen") return irASeccion("resumen", true);
  if (a.seccion === "experiencia") return irASeccion("experiencias");
  irAVista("documentos", { foco: false });
  $("subir-otro").scrollIntoView({ behavior: "smooth" });   // lo que falta está en el CV original: se sube uno corregido
}

async function pedirAvisos(ruta, cuerpo, mensaje) {
  const r = await api(ruta, { metodo: "PUT", cuerpo });
  if (!r.ok) return avisar(r.motivo, true);
  avisar(mensaje);
  await cargarAvisos(perfilActual?.preguntas_pendientes || []);
}

// «Dar por visto» de un aviso agrupado marca todos sus elementos; si cambia la causa de uno, vuelve solo ese.
async function verAviso(a) {
  for (const x of a.elementos) {
    const r = await api("/api/perfil/avisos/visto", { metodo: "PUT", cuerpo: { clave: x.clave, huella: x.huella } });
    if (!r.ok) return avisar(r.motivo, true);
  }
  avisar("Hecho: no te lo volveremos a decir mientras no cambie.");
  await cargarAvisos(perfilActual?.preguntas_pendientes || []);   // también lo quita de «Por hacer»
}

const MENSAJE_LONGITUD = {
  mantener: "Hecho: al redactar un CV para una oferta, Horma conservará todas tus experiencias. Tu CV completo no cambia.",
  sintetizar: "Hecho: al redactar un CV para una oferta, Horma elegirá las experiencias que encajan. Tu CV completo no cambia.",
};
const elegirLongitud = (longitud) => pedirAvisos("/api/perfil/longitud", { longitud }, MENSAJE_LONGITUD[longitud]);

const ETIQUETA_AVISO = { hueco: "Hueco", largo: "CV largo", sin_resumen: "Sin resumen",
                         sin_descripcion: "Sin descripción", sin_cifras: "Sin cifras", sin_contacto: "Sin contacto" };

// «Añadir» en un hueco pregunta qué fue y abre Experiencia u «Otras actividades» (RF-10.14i).
function preguntarTipoDeHueco(li, acciones) {
  if (li.querySelector(".tipo-hueco")) return;
  const caja = nodo("div", null, "fila tipo-hueco");
  caja.append(nodo("span", TEXTOS.preguntaTipoHueco));
  for (const [texto, clave] of [["Un empleo", "experiencias"], ["Otra cosa", "actividades"]]) {
    const b = nodo("button", texto, "secundario");
    b.type = "button";
    b.addEventListener("click", () => irASeccion(clave, true));
    caja.append(b);
  }
  li.insertBefore(caja, acciones);
}

// «Ideas para medirlo» (RF-13.4b): las preguntas generales salen al momento; las del puesto, cuando las da Horma.
// Son solo preguntas: no entran en el CV (lo que cuenta es lo que ella escribe en la experiencia).
function claveDeIdea(x, pregunta) {   // la misma pregunta del mismo puesto actualiza su respuesta, no la duplica
  let h = 5381;
  for (const ch of `${x.puesto}|${x.empresa || ""}|${pregunta}`) h = ((h * 33) ^ ch.codePointAt(0)) >>> 0;
  return `logro:${h.toString(36)}`;
}

async function mostrarIdeas(caja, indice) {
  if (caja.dataset.listo) { caja.hidden = !caja.hidden; return; }
  caja.dataset.listo = "1";
  const x = perfilActual?.experiencias?.[indice];
  const cuadros = [];   // [pregunta, cuadro de texto]: lo que escribe se guarda con «Añadir al CV» (D-301)
  const previas = {};
  const guardadas = await api("/api/entrevista");
  if (guardadas.ok) for (const r of guardadas.datos.respuestas) if (r.clave) previas[r.clave] = r.respuesta;
  const lista = (titulo, preguntas) => {
    const g = nodo("div", null, "grupo-avisos");
    g.append(nodo("h4", titulo, "etiqueta-mono"));
    const ul = nodo("ul", null, "lista");
    ul.append(...preguntas.map((p) => {
      const li = nodo("li");
      const area = nodo("textarea");
      area.rows = 2;
      area.maxLength = 5000;
      area.setAttribute("aria-label", `${TEXTOS.ideasRespuesta}: ${p}`);
      if (x?.puesto) area.value = previas[claveDeIdea(x, p)] || "";
      cuadros.push([p, area]);
      li.append(nodo("span", p), area);
      return li;
    }));
    g.append(ul);
    return g;
  };
  const anadir = () => {
    if (!x?.puesto) return;
    const b = nodo("button", TEXTOS.ideasAnadir);
    b.type = "button";
    const estado = nodo("p", null, "suave");
    estado.setAttribute("role", "status");
    b.addEventListener("click", async () => {
      const con = cuadros.filter(([, a]) => a.value.trim());
      if (!con.length) { estado.textContent = TEXTOS.ideasNadaQueGuardar; return; }
      b.disabled = true;
      let hechas = 0;
      for (const [pregunta, area] of con) {
        const r = await api("/api/entrevista/respuestas", { metodo: "POST", cuerpo: {
          origen: "formulario", clave: claveDeIdea(x, pregunta), pregunta: `${x.puesto}${x.empresa ? ` en ${x.empresa}` : ""}: ${pregunta}`,
          respuesta: area.value } });
        if (!r.ok) { estado.textContent = r.motivo; break; }
        hechas += 1;
      }
      b.disabled = false;
      if (hechas === con.length) estado.textContent = TEXTOS.ideasGuardadas(hechas);
    });
    caja.append(b, estado);
  };
  caja.append(nodo("p", TEXTOS.ideasAviso, "suave"));
  const generales = await api("/api/perfil/ideas-logros/generales");
  if (generales.ok) caja.append(lista(TEXTOS.ideasGenerales, generales.datos.generales));
  if (!x?.puesto) return;
  const espera = nodo("p", TEXTOS.ideasCargando, "suave");
  caja.append(espera);
  const r = await api("/api/perfil/ideas-logros", { metodo: "POST", cuerpo: { cargo: x.puesto, descripcion: x.descripcion || "" } });
  espera.remove();
  if (r.ok && r.datos.del_puesto.length) caja.append(lista(TEXTOS.ideasDelPuesto(x.empresa), r.datos.del_puesto));
  else caja.append(nodo("p", r.ok ? TEXTOS.ideasSinPuesto : r.motivo, "suave"));
  anadir();
}

// Mismo diseño que las preguntas: etiqueta, titular y acciones (la primera, destacada).
function avisoFila(a) {
  const li = nodo("li", null, "tarjeta aviso-accion");
  li.append(nodo("span", ETIQUETA_AVISO[a.regla] || "Aviso", "estado apagado"));
  li.append(nodo("h3", a.texto));
  if (a.regla === "sin_cifras") li.append(nodo("p", TEXTOS.ejemplosCifras, "suave"));   // RF-10.14k
  const ideas = nodo("div", null, "ideas-medir");   // sus preguntas, que se abren y se cierran
  const botonIdeas = (indice, caja) => {
    const b = nodo("button", TEXTOS.ideasBoton, "secundario");
    b.type = "button";
    b.addEventListener("click", () => mostrarIdeas(caja, indice));
    return b;
  };
  if (a.elementos.length > 1) {   // aviso agrupado: sus elementos debajo (RF-10.13)
    const ul = nodo("ul", null, "lista");
    ul.append(...a.elementos.map((x) => {
      const item = nodo("li");
      const e = nodo("div", null, "fila");
      const caja = nodo("div", null, "ideas-medir");
      item.append(e, caja);
      e.append(nodo("span", x.texto, "suave"));
      if (x.indice != null) {   // un «Corregir» por experiencia
        const b = nodo("button", "Corregir", "secundario");
        b.type = "button";
        b.addEventListener("click", () => corregirExperiencia(x.indice));
        e.append(b);
        if (a.regla === "sin_cifras") e.append(botonIdeas(x.indice, caja));
      }
      return item;
    }));
    li.append(ul);
  }
  const acciones = nodo("div", null, "fila acciones-aviso");
  const boton = (texto, alPulsar) => {
    const b = nodo("button", texto, acciones.children.length ? "secundario" : null);
    b.type = "button";
    b.addEventListener("click", alPulsar);
    acciones.append(b);
  };
  if (a.clave === "largo") {   // dos opciones en lugar de «Corregir» (RF-9.2d)
    li.classList.add("aviso-longitud");
    boton("Mantener la longitud", () => elegirLongitud("mantener"));
    boton("Que Horma lo sintetice", () => elegirLongitud("sintetizar"));
  } else {
    const porElemento = a.elementos.length > 1 && a.elementos.every((x) => x.indice != null);   // cada uno tiene su «Corregir»
    if (a.seccion === "hueco") boton("Añadir", () => preguntarTipoDeHueco(li, acciones));
    else if (!porElemento) boton("Corregir", () => (a.elementos[0]?.indice != null ? corregirExperiencia(a.elementos[0].indice) : corregirAviso(a)));
    if (a.regla === "sin_cifras" && a.elementos.length === 1 && a.elementos[0].indice != null) {
      boton(TEXTOS.ideasBoton, () => mostrarIdeas(ideas, a.elementos[0].indice));
    }
    boton("Dar por visto", () => verAviso(a));
  }
  li.append(acciones, ideas);
  return li;
}

// «Por hacer» (RF-20.11): una fila por tarea y un solo botón cada una. Las preguntas se responden ahí; un aviso
// agrupado lleva con «Corregir» o «Añadir» a la vista y al dato donde se resuelve; la entrevista, a la suya.
let tareasDelPerfil = 0;
let tareaEntrevista = null;   // { texto, boton, titulo } cuando la entrevista está sin empezar o a medias

function avisoTarea(a) {
  const li = nodo("li", null, "tarjeta aviso-accion");
  li.append(nodo("span", ETIQUETA_AVISO[a.regla] || "Aviso", "estado apagado"));
  li.append(nodo("h3", a.texto));
  const acciones = nodo("div", null, "fila acciones-aviso");
  const hueco = a.seccion === "hueco";
  const textoBoton = hueco ? "Añadir" : a.clave === "largo" ? "Elegir" : "Corregir";
  const b = nodo("button", textoBoton);
  b.type = "button";
  b.addEventListener("click", () => irAlAviso(a));
  acciones.append(b);
  li.append(acciones);
  return li;
}

function filaDeEntrevista() {
  const li = nodo("li", null, "tarjeta aviso-accion");
  li.append(nodo("span", "Entrevista", "estado apagado"));
  li.append(nodo("h3", tareaEntrevista.texto));
  const acciones = nodo("div", null, "fila acciones-aviso");
  const b = nodo("button", tareaEntrevista.boton);
  b.type = "button";
  b.addEventListener("click", () => irAVista("entrevista"));
  acciones.append(b);
  li.append(acciones);
  return li;
}

function actualizarPorHacer() {
  const filas = $("lista-tareas");
  filas.replaceChildren(...(tareaEntrevista ? [filaDeEntrevista()] : []));
  const total = tareasDelPerfil + (tareaEntrevista ? 1 : 0);
  contadores["por-hacer"] = total;
  $("pendientes").hidden = total === 0;
  $("lista-tareas").hidden = !tareaEntrevista;
  $("lista-pendientes").hidden = !tareasDelPerfil;
  $("al-dia").hidden = total > 0;
  pintarMenu();
}

async function cargarAvisos(preguntas) {
  const r = await api("/api/perfil/avisos");
  const items = r.ok ? r.datos.grupos : [];
  $("lista-pendientes").replaceChildren(...preguntas.map(pregunta), ...items.map(avisoTarea));
  avisosActuales = items;
  tareasDelPerfil = preguntas.length + items.length;
  actualizarPorHacer();
  colocarAvisos();
}

// RF-20.12: cada aviso se ve también junto a su dato, con su acción, «Dar por visto» e «Ideas para medirlo». Uno solo de
// una experiencia va bajo ella; un grupo, al principio de su sección. «CV largo» y «CV sin contacto» van en Documentos.
function colocarAvisos() {
  document.querySelectorAll(".aviso-colocado").forEach((n) => n.remove());
  const poner = (destino, nodoAviso, antes = false) => {
    const caja = nodo("ul", null, "lista-editorial aviso-colocado");
    caja.append(nodoAviso);
    if (antes) destino.before(caja); else destino.after(caja);
  };
  for (const a of avisosActuales) {
    if (a.clave === "largo") { $("aviso-largo").append(...avisoColocado(avisoFila(a))); continue; }
    if (a.seccion === "cv_fuente") { poner($("cvs"), avisoFila(a), true); continue; }
    const lista = document.querySelector(`#perfil [data-seccion="${a.seccion === "resumen" ? "resumen" : "experiencias"}"] > ul`);
    if (!lista) continue;
    const indice = a.seccion === "experiencia" && a.elementos.length === 1 ? a.elementos[0].indice : null;
    const experiencia = indice != null ? lista.children[indice] : null;
    if (experiencia) poner(experiencia, avisoFila(a));
    else poner(lista, avisoFila(a), true);
  }
}

function avisoColocado(fila) {   // «CV largo» va dentro del bloque de Tu CV completo, sin su lista
  fila.classList.add("aviso-colocado");
  return [fila];
}

// «Corregir» desde «Por hacer»: a la vista y al dato (RF-20.12).
function irAlAviso(a) {
  if (a.clave === "largo") { irAVista("documentos", { foco: false }); return $("maestro").scrollIntoView({ behavior: "smooth" }); }
  if (a.seccion === "hueco") return irASeccion("actividades");
  if (a.elementos[0]?.indice != null) return corregirExperiencia(a.elementos[0].indice);
  corregirAviso(a);
}

// --- Tu CV completo (RF-9.4, RF-10.4): el texto que usan los redactores, con «Editar» por sección ------------
const SECCION_DEL_MAESTRO = { "Resumen": "resumen", "Experiencia": "experiencias", "Formación": "formacion",
                              "Idiomas": "idiomas", "Habilidades": "habilidades", "Proyectos": "proyectos",
                              "Certificaciones": "certificaciones", "Otras actividades": "actividades",
                              "Información adicional": "otros", "Otros": "otros" };   // «Otros»: maestros viejos

function pintarMaestro(perfil, maestro, creadoEn) {
  $("maestro").hidden = !maestro;
  if (!maestro) return;
  $("maestro-meta").textContent = `Actualizado el ${fecha(creadoEn)}`;
  maestroActual = maestro;
}

// «Ver» abre el CV completo en la Ventana, con «Editar» en cada sección (RF-10.4c).
function verMaestro() {
  const hoja = cvBonito(maestroActual);
  for (const h of hoja.querySelectorAll(".cv-seccion")) {
    const clave = SECCION_DEL_MAESTRO[h.textContent];
    if (!clave) continue;
    h.classList.add("con-editar");
    const editar = nodo("button", "Editar", "secundario");
    editar.type = "button";
    editar.setAttribute("aria-label", `Editar ${h.textContent} en tu perfil`);
    editar.addEventListener("click", () => { $("visor").close(); irASeccion(clave); });
    h.append(editar);
  }
  $("visor-titulo").textContent = "Tu CV completo";
  $("visor-cuerpo").replaceChildren(hoja);
  $("visor").showModal();
}
$("maestro-ver").addEventListener("click", verMaestro);

async function cargarPerfil() {
  clearTimeout(temporizador);
  const r = await api("/api/perfil");
  if (!r.ok) {
    avisar(r.motivo, true);
    return;
  }
  const { perfil, construyendo, aplazado, error, cv_maestro: maestro, creado_en: creadoEn } = r.datos;
  const estado = $("estado-perfil");
  if (!construyendo && !subiendoLote && barraLectura) {
    barraLectura.quitar();
    barraLectura = null;
  }
  // se quita todo menos la barra viva: vaciar el contenedor y recolocarla tras un `await` la hacía parpadear
  for (const hijo of [...estado.children]) if (!(barraLectura && hijo === barraLectura.caja)) hijo.remove();
  if (!construyendo) sessionStorage.removeItem(CLAVE_REHACIENDO);
  if (construyendo) leyendo = true;
  else if (leyendo && perfil) {   // acaba de terminar: ahora sí el mensaje siguiente (RF-10.14n)
    leyendo = false;
    avisar(["Listo: tu perfil está construido.", notaLote].filter(Boolean).join("\n"));
    notaLote = "";
  }
  if (construyendo) {
    const activas = await api("/api/tareas/activas?tipo=perfilar");   // una sola barra, con su % (RF-10.8)
    const tarea = activas.ok && activas.datos.tareas.length ? activas.datos.tareas[0] : null;
    const progreso = tarea ? tarea.progreso : 0;
    // la misma barra en cada consulta: sigue rellenándose en vez de empezar de cero (RF-10.8c)
    const rehaciendo = sessionStorage.getItem(CLAVE_REHACIENDO) === "1";
    if (!barraLectura) barraLectura = barraAvance(estado, rehaciendo ? TEXTOS.actualizandoPerfil : "Estamos leyendo tu CV", false,
                                                 DURACION_TIPICA_S.perfil);
    else if (barraLectura.caja.parentNode !== estado) estado.append(barraLectura.caja);
    if (tarea) barraLectura.vincular(`horma:avance:perfilar:${tarea.id}`);   // al volver de otra pestaña no retrocede
    barraLectura.poner(progreso);
    temporizador = setTimeout(cargarPerfil, 3000);
  }
  // sin presupuesto hoy no hay nada que leer: el aviso queda fijo, sin barra ni consultas (RF-10.18g)
  if (aplazado) {
    await leerUso();   // dice cuándo vuelve a haber margen (RF-17.22)
    estado.append(nodo("p", textoDePerfilAplazado(usoActual), "suave"));
  }
  if (error) estado.append(nodo("p", `No se pudo construir el perfil: ${error}`, "alerta"));
  $("pendientes").hidden = true;
  $("maestro").hidden = true;
  $("datos").hidden = true;
  $("pantalla").hidden = !perfil;   // sin perfil, solo «Sube tu CV» (RF-10.5)
  $("sube-cv").hidden = !!perfil;
  if (!perfil) {   // su nombre, el de Google si no ha escrito otro, ya puesto en el campo
    const contacto = await api("/api/perfil/contacto");
    if (contacto.ok && contacto.datos.nombre && !$("tu-nombre").value) $("tu-nombre").value = contacto.datos.nombre;
    return;
  }

  perfilActual = perfil;
  entidadesActuales = { nombres: r.datos.entidades || {}, texto: r.datos.texto_entidad || "" };
  await cargarAvisos(perfil.preguntas_pendientes || []);
  pintarMaestro(perfil, maestro, creadoEn);

  $("datos").hidden = false;
  const cont = $("perfil");
  cont.replaceChildren();
  const contacto = await api("/api/perfil/contacto");
  cont.append(filaContacto(contacto.ok ? contacto.datos : {}));
  if (perfil.genero_puestos) {
    const fila = nodo("div", null, "fila");
    fila.append(nodo("p", `Tus puestos se escriben en género ${perfil.genero_puestos}.`, "suave"));
    const otro = perfil.genero_puestos === "femenino" ? "masculino" : "femenino";
    const cambiar = nodo("button", `Cambiar a ${otro}`, "secundario");
    cambiar.type = "button";
    cambiar.addEventListener("click", () => cambiarPerfil("/api/perfil/datos", "PATCH",
                                                          { campo: "genero_puestos", dato: { valor: otro } }));
    fila.append(cambiar);
    cont.append(fila);
  }
  if (perfil.taxonomia) {
    const t = perfil.taxonomia;
    const fila = nodo("div", null, "fila fila-junta");
    const cambiar = nodo("a", "Cambiar", "boton boton-texto");
    cambiar.href = "/ofertas#que-buscas";
    fila.append(nodo("p", `Horma te busca ofertas de: ${etiqueta(t.familia)} · ${etiqueta(t.nivel)}`, "suave"), cambiar);
    cont.append(fila);
  }
  let formacion = null;
  for (const [clave, titulo] of SECCIONES) {
    const valor = perfil[clave];
    const elementos = Array.isArray(valor) ? valor : valor ? [valor] : [];
    if (!elementos.length && !AYUDA[clave] && clave !== "resumen") continue;
    const esLista = Array.isArray(valor);
    const bloque = seccion(titulo, elementos.map((d, i) => dato(clave, d, esLista ? i : null)), clave);
    if (clave === "formacion") formacion = bloque;
    // «Formación» reúne los títulos y, debajo, «Cursos y certificados» (RF-10.14g)
    if (clave === "certificaciones" && formacion) formacion.append(bloque);
    else cont.append(bloque);
    if (clave === "resumen" && (perfil.resumenes || []).length > 1) cont.append(otrosResumenes(perfil.resumenes));
  }
  colocarAvisos();
  if (perfil.instrucciones_embebidas && perfil.instrucciones_embebidas.length) {
    cont.append(nodo("p", `Tu CV contenía ${perfil.instrucciones_embebidas.length} instrucción(es) dirigidas a una IA. Se han registrado y no se han ejecutado.`, "alerta"));
  }
}

// Un resumen por CV (RF-10.14d): se guardan todos y, al redactar un CV, Horma elige el que mejor encaja.
function otrosResumenes(resumenes) {
  const d = nodo("details", null, "leer");
  d.append(nodo("summary", `Resumen de cada uno de tus CV (${resumenes.length})`));
  d.append(nodo("p", TEXTOS.resumenesPorCv, "suave"));
  const ul = nodo("ul", null, "lista");
  ul.append(...resumenes.map((r) => nodo("li", r.valor)));
  d.append(ul);
  return d;
}

// --- CV subidos -----------------------------------------------------------------------------
function tarjetaCv(c, _i, todos) {
  const li = nodo("li", null, "tarjeta");
  li.append(nodo("span", { carta: "Carta", fuente: "CV" }[c.clase] || "Documento", "estado apagado"));
  const titulo = nodo("h3", c.nombre);
  li.append(titulo);
  li.append(nodo("p", `${c.nombre_original} · ${c.tipo.toUpperCase()} · ${Math.max(1, Math.round(c.tamano / 1024))} KB · ${fecha(c.creado_en)}`, "suave"));
  const marca = nodo("label", null, "casilla");
  const casilla = nodo("input");
  casilla.type = "checkbox";
  casilla.checked = !!c.escrito_por_ella;
  casilla.addEventListener("change", async () => {
    const r = await api(`/api/cv/${c.id}/escrito-por-ella`, { metodo: "PUT", cuerpo: { escrito_por_ella: casilla.checked } });
    if (!r.ok) { casilla.checked = !casilla.checked; return avisar(r.motivo, true); }
    avisar(casilla.checked ? "Marcado como escrito por ti." : "Marca quitada.");
  });
  marca.append(casilla, " Lo escribí yo");
  li.append(marca);
  const esCv = c.clase === "fuente";
  const cambiar = nodo("button", esCv ? "Es una carta" : "Es un CV", "secundario");   // RF-20.13
  cambiar.type = "button";
  cambiar.addEventListener("click", async () => {
    const r = await api(`/api/cv/${c.id}/clase`, { metodo: "PATCH", cuerpo: { clase: esCv ? "carta" : "fuente" } });
    if (!r.ok) return avisar(r.motivo, true);
    avisar(esCv ? "Ahora es una carta." : "Ahora es un CV; se está rehaciendo tu perfil.");
    await cargarCvs();
    await cargarPerfil();
    await cargarEstilo();
  });
  const fila = nodo("div", null, "fila");
  const mas = nodo("details", null, "mas-acciones");   // «Más» usa el Plegable de la guía (RF-20.16)
  mas.append(nodo("summary", "Más"));
  const masFila = nodo("div", null, "fila");
  mas.append(masFila);
  const descargar = nodo("a", c.tipo === "docx" ? "Descargar original" : "Descargar", "boton secundario");
  descargar.href = `/api/cv/${c.id}/archivo`;
  const renombrar = nodo("button", "Cambiar nombre", "secundario");
  renombrar.type = "button";
  renombrar.addEventListener("click", () => {
    fila.hidden = true;
    const f = nodo("form", null, "fila editor");
    const i = nodo("input");
    i.type = "text";
    i.maxLength = 80;
    i.required = true;
    i.value = c.nombre;
    i.setAttribute("aria-label", "Nombre del CV");
    const cancelar = nodo("button", "Cancelar", "secundario");
    cancelar.type = "button";
    cancelar.addEventListener("click", () => { f.remove(); fila.hidden = false; });
    f.append(i, nodo("button", "Guardar"), cancelar);
    f.addEventListener("submit", async (e) => {
      e.preventDefault();
      const r = await api(`/api/cv/${c.id}`, { metodo: "PATCH", cuerpo: { nombre: i.value } });
      if (!r.ok) return avisar(r.motivo, true);
      avisar("Nombre cambiado.");
      await cargarCvs();
    });
    li.append(f);
    i.focus();
  });
  const ver = nodo("button", "Ver", "secundario");   // un DOCX no se muestra: se enseña su texto (RF-10.14c)
  ver.type = "button";
  ver.addEventListener("click", () => abrirVisor(c));
  fila.append(ver);
  const papelera = nodo("button", "Borrar", "secundario");
  papelera.type = "button";
  const ultimoCv = esCv && todos.filter((x) => x.clase === "fuente").length === 1;   // su borrado deja sin perfil
  papelera.setAttribute("aria-label", `${esCv ? "Borrar el CV" : "Borrar la carta"} ${c.nombre}`);
  papelera.addEventListener("click", () => {
    fila.hidden = true;
    const conf = nodo("div", null, "fila editor");
    const si = nodo("button", "Eliminar", "secundario");
    si.type = "button";
    const no = nodo("button", "Cancelar", "secundario");
    no.type = "button";
    no.addEventListener("click", () => { conf.remove(); fila.hidden = false; });
    si.addEventListener("click", async () => {
      const r = await api(`/api/cv/${c.id}`, { metodo: "DELETE" });
      if (!r.ok) return avisar(r.motivo, true);
      if (esCv && !ultimoCv) sessionStorage.setItem(CLAVE_REHACIENDO, "1");
      const sinAbrir = r.datos.copias_sin_abrir;
      avisar((!esCv ? TEXTOS.cartaEliminada : ultimoCv ? TEXTOS.ultimoCvEliminado : TEXTOS.cvEliminado)
        + (sinAbrir ? ` ${TEXTOS.entidad.sinAbrir(sinAbrir)}` : ""), !!sinAbrir);
      await cargarCvs();
      await cargarPerfil();   // el perfil se rehace con los CV que quedan (RF-10.14)
    });
    const conNombre = esCv && cvSeLlevaNombre(perfilActual, entidadesActuales.nombres, c.id);
    const aviso = !esCv ? TEXTOS.confirmarEliminarCarta
      : ultimoCv ? (conNombre ? TEXTOS.confirmarEliminarUltimoCvConNombre : TEXTOS.confirmarEliminarUltimoCv)
        : (conNombre ? TEXTOS.confirmarEliminarCvConNombre : TEXTOS.confirmarEliminarCv);
    conf.append(nodo("span", aviso), si, no);
    li.append(conf);
    no.focus();
  });
  if (c.original_legible) masFila.append(descargar);   // sin original no hay «Descargar» (RF-15.39)
  masFila.append(renombrar, cambiar);
  if (c.tiene_original) masFila.append(botonBorrarOriginal(c, li, fila));
  masFila.append(papelera);
  fila.append(mas);
  li.append(fila);
  return li;
}

function botonBorrarOriginal(c, li, fila) {   // RF-15.40: se borra el archivo; el texto leído se queda
  const boton = nodo("button", TEXTOS.original.borrar, "secundario");
  boton.type = "button";
  boton.addEventListener("click", () => {
    fila.hidden = true;
    const conf = nodo("div", null, "fila editor");
    const si = nodo("button", "Borrar", "secundario");
    si.type = "button";
    const no = nodo("button", "Cancelar", "secundario");
    no.type = "button";
    no.addEventListener("click", () => { conf.remove(); fila.hidden = false; });
    si.addEventListener("click", async () => {
      const r = await api(`/api/cv/${c.id}/original`, { metodo: "DELETE" });
      if (!r.ok) return avisar(r.motivo, true);
      avisar(TEXTOS.original.borrado);
      await cargarCvs();
    });
    conf.append(nodo("span", TEXTOS.original.confirmarBorrar), si, no);
    li.append(conf);
    no.focus();
  });
  return boton;
}

// Leída una subida, ¿guardamos el original? (RF-15.37). Siempre, se haya detectado algo o no. Los archivos esperan
// aquí, no en el servidor: cerrar, recargar o salir es no guardarlos.
function preguntarOriginales(documentos) {
  if (!documentos.length) return;
  const t = TEXTOS.original;
  const varios = documentos.length > 1;
  const v = nodo("dialog", null, "ventana");
  v.id = "guardar-original";
  v.setAttribute("aria-labelledby", "guardar-original-titulo");
  const cab = nodo("header", null, "fila");
  const titulo = nodo("h3", varios ? t.tituloVarios : t.titulo, "titulo-oferta");
  titulo.id = "guardar-original-titulo";
  const cerrar = nodo("button", "Cerrar", "secundario");
  cerrar.type = "button";
  cerrar.addEventListener("click", () => v.close());
  cab.append(titulo, cerrar);
  const cuerpo = nodo("div", null, "ventana-cuerpo");
  for (const d of documentos.filter((x) => x.lineas.length)) {   // RF-15.6: solo aquí, nada de ellas se guarda
    const alerta = nodo("div", null, "datos-delicados");
    const lista = nodo("ul");
    lista.append(...d.lineas.map((l) => nodo("li", l)));
    alerta.append(nodo("p", t.alerta(d.nombre), "alerta"), lista);
    cuerpo.append(alerta);
  }
  if (documentos.some((x) => x.lineas.length)) cuerpo.append(nodo("p", t.quitados));
  for (const d of documentos.filter((x) => x.cambiadas.length)) {   // RF-15.47: tal como estaban, solo aquí
    const alerta = nodo("div", null, "datos-delicados");
    const lista = nodo("ul");
    lista.append(...d.cambiadas.map((l) => nodo("li", l)));
    // «en ese empleo» solo cambia una entidad LGTBI (D-388); el resto son voluntariados
    const empleo = d.cambiadas.every((l) => /lgtb|lgbt|arco[ií]ris|gay|lesbian|trans/i.test(l) && !/voluntari|colabor/i.test(l));
    alerta.append(lista);
    cuerpo.append(alerta, nodo("p", TEXTOS.entidad.leido(empleo ? "empleo" : "voluntariado")));
  }
  cuerpo.append(nodo("p", varios ? t.preguntaVarios : t.pregunta));
  const acciones = nodo("div", null, "fila");
  const guardar = nodo("button", varios ? t.guardarVarios : t.guardar, "secundario");
  const no = nodo("button", varios ? t.noGuardarVarios : t.noGuardar, "secundario");
  guardar.type = no.type = "button";
  no.addEventListener("click", () => v.close());
  guardar.addEventListener("click", async () => {
    guardar.disabled = no.disabled = true;
    let fallo = null;
    for (const d of documentos) {
      const datos = new FormData();
      datos.append("archivo", d.archivo);
      if (varios) datos.append("varios", "true");
      const r = await api(`/api/cv/${d.id}/original`, { metodo: "PUT", formulario: datos });
      if (!r.ok) fallo = r.motivo;
    }
    v.close();
    avisar(fallo || (varios ? t.guardados : t.guardado), !!fallo);
    await cargarCvs();
  });
  acciones.append(guardar, no);
  cuerpo.append(acciones);
  v.append(cab, cuerpo);
  v.addEventListener("close", () => v.remove());
  document.body.append(v);
  v.showModal();
}

async function abrirVisor(c) {
  if (c.tipo === "docx" || !c.original_legible) {
    const r = await api(`/api/cv/${c.id}/texto`);
    if (!r.ok) return avisar(r.motivo, true);
    const cuerpo = nodo("div");
    cuerpo.append(nodo("p", r.datos.aviso, "suave"), nodo("pre", r.datos.texto, "cv-texto"));
    $("visor-titulo").textContent = c.nombre;
    $("visor-cuerpo").replaceChildren(cuerpo);
    $("visor").showModal();
    return;
  }
  // El móvil no pinta un PDF dentro de la página (M19): cada página, como imagen.
  if (c.tipo === "pdf" && (window.matchMedia("(max-width: 900px)").matches || navigator.pdfViewerEnabled === false)) {
    const r = await api(`/api/cv/${c.id}/paginas`);
    if (!r.ok) return avisar(r.motivo, true);
    const hojas = Array.from({ length: r.datos.paginas }, (_, i) => {
      const n = i + 1;
      const img = nodo("img", null, "visor-pagina");
      img.src = `/api/cv/${c.id}/paginas/${n}`;
      img.alt = `${c.nombre}, página ${n} de ${r.datos.paginas}`;
      return img;
    });
    $("visor-titulo").textContent = c.nombre;
    $("visor-cuerpo").replaceChildren(...hojas);
    $("visor").showModal();
    return;
  }
  const marco = nodo("iframe", null, "visor-marco");
  marco.src = `/api/cv/${c.id}/ver`;
  marco.title = c.nombre;
  $("visor-titulo").textContent = c.nombre;
  $("visor-cuerpo").replaceChildren(marco);
  $("visor").showModal();
}

$("visor-cerrar").addEventListener("click", () => $("visor").close());
$("visor").addEventListener("close", () => $("visor-cuerpo").replaceChildren());

async function cargarCvs() {
  const r = await api("/api/cv");
  if (!r.ok) return avisar(r.motivo, true);
  $("cvs").replaceChildren(...r.datos.map(tarjetaCv));
  $("sin-cvs").hidden = r.datos.length > 0;
  $("n-cvs").textContent = String(r.datos.length);
  contadores.documentos = r.datos.length;
  pintarMenu();
}

// Al elegir los archivos se suben sin otro clic, hasta 5 a la vez en una sola llamada (RF-10.18). Horma detecta si cada
// uno es un CV o una carta (RF-10.14b); si duda de alguno, pregunta una sola vez al final.
const MAX_LOTE = 5;
let resumenLote = null;   // lo acumulado en las llamadas del mismo lote: subidos, repetidos, fallidos, sin guardar

function nuevoResumen() {
  return { subidos: 0, cartas: 0, repetidos: [], fallidos: [], sinGuardar: [], originales: new Map() };
}

function textoResumen(r) {
  const lineas = [];
  if (r.subidos === 1 && !r.repetidos.length && !r.fallidos.length && !r.sinGuardar.length) {
    if (r.cartas === 1) lineas.push("Carta subida; Horma la usará para aprender cómo escribes.");
  } else if (r.subidos) lineas.push(r.subidos === 1 ? "1 archivo subido." : `${r.subidos} archivos subidos.`);
  else lineas.push("No se ha subido ningún archivo.");
  for (const x of r.repetidos) lineas.push(`${x.nombre} ya estaba subido`);
  for (const x of r.fallidos) lineas.push(`${x.nombre}: ${x.motivo}`);
  if (r.sinGuardar.length) lineas.push(TEXTOS.dudososSinResponder(r.sinGuardar));
  return lineas.join("\n");   // «perfil aplazado» lo dice `cargarPerfil`, fijo, para que no salga dos veces
}

function quitarBarraLote() {
  subiendoLote = false;
  if (barraLectura) {
    barraLectura.quitar();
    barraLectura = null;
  }
}

async function enviarLote(archivos, { clases = null, cerrar = false } = {}) {
  const datos = new FormData();
  for (const a of archivos) datos.append("archivos", a);
  for (const c of clases || []) datos.append("clases", c);
  if (cerrar) datos.append("cerrar", "true");
  const tuNombre = $("tu-nombre").value.trim();   // solo está a la vista antes del primer CV (RF-15.2)
  if (tuNombre && !$("sube-cv").hidden) datos.append("tu_nombre", tuNombre);
  avisar("");
  sessionStorage.removeItem(CLAVE_REHACIENDO);   // subir un CV es leer, no rehacer
  $("pregunta-clase").hidden = true;
  // una sola barra continua, creada ahora: `cargarPerfil` la reutiliza en vez de pintar otra (RF-10.18h)
  subiendoLote = true;
  if (!barraLectura && archivos.length) {
    barraLectura = barraAvance($("estado-perfil"), archivos.length > 1 ? TEXTOS.leyendoArchivos(archivos.length) : "Estamos leyendo tu CV",
                               false, DURACION_TIPICA_S.perfil);
  }
  const r = await api("/api/cv/lote", { metodo: "POST", formulario: datos });
  if (!r.ok) {
    quitarBarraLote();
    return avisar(r.motivo, true);
  }
  const d = r.datos;
  resumenLote = resumenLote || nuevoResumen();
  resumenLote.subidos += d.subidos.length;
  resumenLote.cartas += d.subidos.filter((x) => x.clase === "carta").length;
  resumenLote.repetidos.push(...d.repetidos);
  resumenLote.fallidos.push(...d.fallidos);
  // lo recién leído y lo repetido que aún no tiene original: por esos se pregunta al final (RF-15.37)
  for (const x of [...d.subidos, ...d.repetidos.filter((r) => r.id && !r.tiene_original)]) {
    const archivo = archivos[x.indice];
    resumenLote.originales.set(x.id, { id: x.id, nombre: archivo.name, archivo, lineas: x.lineas_quitadas || [],
                                        cambiadas: x.nombres_cambiados || [] });
  }
  if (d.perfil === "pendiente_de_respuesta" || d.dudosos.length) {
    quitarBarraLote();
    await cargarCvs();
    return preguntarClases(d.dudosos.map((x) => ({ nombre: x.nombre, archivo: archivos[x.indice] })));
  }
  const resumen = resumenLote;
  resumenLote = null;
  subiendoLote = false;
  if (d.perfil === "en_marcha") {
    // RF-10.14n y 10.18i: mientras lee, solo la barra; el resultado sale junto al «Listo» al terminar
    notaLote = textoResumen(resumen);
  } else {
    quitarBarraLote();
    avisar(textoResumen(resumen));
  }
  preguntarOriginales([...resumen.originales.values()]);
  await cargarCvs();
  await cargarPerfil();
  await cargarEstilo();
}

function preguntarClases(dudosos) {
  const caja = $("pregunta-clase");
  const texto = nodo("p", TEXTOS.preguntaLote, null);
  texto.id = "pregunta-clase-texto";
  const filas = nodo("div", null, "rejilla-clases");
  const elegidos = [];
  for (const d of dudosos) {
    const etiqueta = nodo("label", null, null);
    etiqueta.append(nodo("span", d.nombre, "nombre-doc"));
    const selector = nodo("select", null, null);
    for (const [valor, nombre] of [["", "Elige…"], ["fuente", "CV"], ["carta", "Carta"]]) {
      const o = nodo("option", nombre, null);
      o.value = valor;
      if (!valor) o.selected = true;
      selector.append(o);
    }
    etiqueta.append(selector);
    elegidos.push(selector);
    filas.append(etiqueta);
  }
  const acciones = nodo("div", null, "fila");
  const seguir = nodo("button", "Continuar", null);
  seguir.type = "button";
  seguir.addEventListener("click", () => elegidos.some((s) => !s.value)
    ? avisar(TEXTOS.preguntaLoteElegir, true)
    : enviarLote(dudosos.map((d) => d.archivo), { clases: elegidos.map((s) => s.value) }));
  const cerrar = nodo("button", "Ahora no", "secundario");
  cerrar.type = "button";
  cerrar.addEventListener("click", () => {
    resumenLote.sinGuardar.push(...dudosos.map((d) => d.nombre));
    enviarLote([], { cerrar: true });
  });
  acciones.append(seguir, cerrar);
  caja.replaceChildren(texto, filas, acciones);
  caja.hidden = false;
  avisar("");
  caja.scrollIntoView({ block: "start", behavior: "smooth" });   // en el móvil la caja queda sobre las tarjetas
  elegidos[0].focus({ preventScroll: true });
}

async function subirDocumento(entrada, nombreVisible) {
  const archivos = [...entrada.files];
  const reponer = () => {
    entrada.value = "";
    if (nombreVisible) nombreVisible.textContent = "Ningún archivo seleccionado";
  };
  if (archivos.length > MAX_LOTE) {   // no se sube ninguno (RF-10.18b)
    reponer();
    return avisar(TEXTOS.maxLote, true);
  }
  if (nombreVisible) nombreVisible.textContent = archivos.length > 1 ? `${archivos.length} archivos` : archivos[0] ? archivos[0].name : "Ningún archivo seleccionado";
  if (!archivos.length) return;
  if (!$("sube-cv").hidden && !$("tu-nombre").value.trim()) {   // sin nombre no se sube (RF-15.2)
    reponer();
    $("tu-nombre").focus();
    return avisar("Escribe tu nombre antes de subir tu CV: sale en tus CV y cartas.", true);
  }
  entrada.disabled = true;
  resumenLote = nuevoResumen();
  try {
    await enviarLote(archivos);
  } finally {
    entrada.disabled = false;
    reponer();
  }
}

$("archivo").addEventListener("change", () => subirDocumento($("archivo"), $("archivo-nombre")));
$("archivo-doc").addEventListener("change", () => subirDocumento($("archivo-doc"), null));

// --- Guía de estilo ---------------------------------------------------------------------------
let estiloVisto = null;
let esperaEstilo = null;

const MAX_RASGOS = 5;
const PERSONAS = { primera: "primera persona", impersonal: "impersonal" };

// Resumen de la guía (RF-7.5c): una frase de tono y dos líneas, «Usas» y «Evitas», con 5 rasgos como máximo.
function resumirEstilo(g) {
  const cont = nodo("div", null, "estilo-resumen");
  const vinetas = g.vinetas ? `; en cada puesto: ${g.vinetas.replace(/[.\s]+$/, "")}` : "";
  cont.append(nodo("p", `Escribes en registro ${g.registro}, en ${PERSONAS[g.persona] || g.persona}, con frases ${g.longitud_frase}s${vinetas}.`));
  // Un rasgo por viñeta (RF-10.14l); «Evitas» vacío lo dice en lugar de dejar un guion.
  const lista = (titulo, rasgos, vacio) => {
    const caja = nodo("div");
    caja.append(nodo("p", `${titulo}:`, "etiqueta-mono"));
    if (!rasgos.length) {
      caja.append(nodo("p", vacio, "suave"));
      return caja;
    }
    const ul = nodo("ul", null, "lista");
    ul.append(...rasgos.slice(0, MAX_RASGOS).map((r) => nodo("li", r.rasgo)));
    caja.append(ul);
    return caja;
  };
  cont.append(lista("Usas", g.expresiones, TEXTOS.usasVacio), lista("Evitas", g.evita, TEXTOS.evitasVacio));
  return cont;
}

function pintarGuia(g) {
  $("estilo-guia").replaceChildren(resumirEstilo(g));
}

function editorGuia(g) {
  const f = nodo("form", null, "editor");
  const sel = (id, etiqueta, valores, actual) => {
    const l = nodo("label", etiqueta);
    const s = nodo("select");
    s.id = id;
    for (const v of valores) { const o = nodo("option", v); o.value = v; o.selected = v === actual; s.append(o); }
    l.append(s);
    return l;
  };
  const lista = (id, etiqueta, rs) => {
    const l = nodo("label", `${etiqueta} (una por línea)`);
    const t = nodo("textarea");
    t.id = id;
    t.rows = 4;
    t.value = rs.map((r) => r.rasgo).join("\n");
    l.append(t);
    return l;
  };
  const vin = nodo("label", "Cómo escribes lo que hiciste");
  const vi = nodo("input");
  vi.id = "e-vinetas";
  vi.maxLength = 200;
  vi.value = g.vinetas;
  vin.append(vi);
  const guardar = nodo("button", "Guardar guía");
  const cancelar = nodo("button", "Cancelar", "secundario");
  cancelar.type = "button";
  cancelar.addEventListener("click", () => { f.remove(); $("estilo-editar").hidden = false; });
  f.append(sel("e-registro", "Registro", ["formal", "cercano", "neutro"], g.registro),
           sel("e-persona", "Persona", ["primera", "impersonal"], g.persona),
           sel("e-longitud", "Longitud de frase", ["corta", "media", "larga"], g.longitud_frase), vin,
           lista("e-expresiones", "Expresiones que usas", g.expresiones), lista("e-evita", "Lo que evitas", g.evita),
           nodo("div", null, "fila"));
  f.lastChild.append(guardar, cancelar);
  f.addEventListener("submit", async (e) => {
    e.preventDefault();
    // las citas de origen se conservan para los rasgos que no cambian; las nuevas quedan sin cita
    const citas = new Map([...g.expresiones, ...g.evita].map((r) => [r.rasgo, r.cita]));
    const leer = (id) => $(id).value.split("\n").map((x) => x.trim()).filter(Boolean)
      .map((rasgo) => ({ rasgo, cita: citas.get(rasgo) || "" }));
    const cuerpo = { registro: $("e-registro").value, persona: $("e-persona").value,
                     longitud_frase: $("e-longitud").value, vinetas: $("e-vinetas").value.trim(),
                     expresiones: leer("e-expresiones"), evita: leer("e-evita") };
    const r = await api("/api/estilo", { metodo: "PUT", cuerpo });
    if (!r.ok) return avisar(r.motivo, true);
    avisar("Guía guardada.");
    f.remove();
    await cargarEstilo();
  });
  return f;
}

async function cargarEstilo() {
  const r = await api("/api/estilo");
  if (!r.ok) return;
  const e = r.datos;
  estiloVisto = e;
  $("estilo").hidden = !(e.guia || e.hay_documentos || e.analizando);
  $("sin-estilo").hidden = !$("estilo").hidden;   // la vista nunca queda vacía (RF-20.14)
  $("estilo-reanalizar").disabled = e.analizando || !e.hay_documentos;
  $("estilo-editar").hidden = !e.guia || e.analizando;   // lo editado durante el análisis se perdería
  if (e.analizando) document.querySelector("#estilo form.editor")?.remove();
  if (e.analizando) $("estilo-estado").textContent = "Analizando tu estilo…";
  else if (e.guia) $("estilo-estado").textContent = e.origen === "usuaria" ? "Editada por ti" : "Hecha por Horma";
  else $("estilo-estado").textContent = "Todavía no hay guía.";
  if (e.guia) pintarGuia(e.guia); else $("estilo-guia").replaceChildren();
  clearTimeout(esperaEstilo);
  if (e.analizando) esperaEstilo = setTimeout(cargarEstilo, 3000);
}

$("estilo-editar").addEventListener("click", () => {
  if (!estiloVisto || !estiloVisto.guia) return;
  $("estilo-editar").hidden = true;
  $("estilo-guia").after(editorGuia(estiloVisto.guia));
});

$("estilo-reanalizar").addEventListener("click", async () => {
  const r = await api("/api/estilo/analizar", { metodo: "POST", cuerpo: {} });
  if (!r.ok) return avisar(r.motivo, true);
  avisar("Analizando tu estilo; tarda un momento.");
  await cargarEstilo();
});


// --- Las cinco vistas de Perfil (spec 020, RF-20.6 a RF-20.10): una sola página, una dirección por vista ---------
const VISTAS = [["por-hacer", "Por hacer", "pendientes"], ["tu-perfil", "Tu perfil", ""],
                ["documentos", "Tu CV y documentos", "documentos"], ["como-escribes", "Cómo escribes", ""],
                ["entrevista", "Tu entrevista", "sin responder"]];
const contadores = { "por-hacer": 0, documentos: 0, entrevista: 0 };
const esMovil = window.matchMedia("(max-width: 900px)");
let vistaActual = null;

const vistaDeLaDireccion = () => {
  const clave = (location.pathname.match(/^\/perfil\/([^/]+)\/?$/) || [])[1];
  return VISTAS.some(([c]) => c === clave) ? clave : null;
};

// RF-20.8 y 20.10: en `/perfil`, «Por hacer» si hay tareas (en el móvil, siempre, con la lista de apartados debajo)
// y, si no, «Tu perfil».
const vistaPorDefecto = () => (esMovil.matches || contadores["por-hacer"] ? "por-hacer" : "tu-perfil");

function pintarMenu() {
  const menu = $("menu-perfil");
  menu.replaceChildren();
  for (const [clave, nombre, palabra] of VISTAS) {
    const a = nodo("a", nombre);
    a.href = `/perfil/${clave}`;
    a.dataset.enlace = clave;
    const n = contadores[clave] || 0;
    if (n) {   // un contador a 0 no se ve; el lector de pantalla lo oye con su palabra («4 pendientes»)
      const c = nodo("span", String(n), "estado");
      c.append(nodo("span", ` ${palabra}`, "solo-lector"));
      a.append(c);
    }
    if (clave === vistaActual) a.setAttribute("aria-current", "page");
    menu.append(a);
  }
}

function mostrarVista(foco = false) {
  const enRaiz = !vistaDeLaDireccion();
  vistaActual = vistaDeLaDireccion() || vistaPorDefecto();
  for (const s of document.querySelectorAll("[data-vista]")) s.hidden = s.dataset.vista !== vistaActual;
  $("titulo-vista").textContent = VISTAS.find(([c]) => c === vistaActual)[1];
  document.body.classList.toggle("perfil-raiz", enRaiz);
  pintarMenu();
  if (foco) $("titulo-vista").focus();
}

// Cambia de vista como un enlace normal: con su dirección y el botón de atrás del navegador (RF-20.7).
function irAVista(clave, { foco = true } = {}) {
  if (vistaActual === clave && vistaDeLaDireccion() === clave) return;
  history.pushState({}, "", `/perfil/${clave}`);
  mostrarVista(foco);
  window.scrollTo(0, 0);
}

$("menu-perfil").addEventListener("click", (e) => {
  const a = e.target.closest("a[data-enlace]");
  if (!a || e.ctrlKey || e.metaKey || e.shiftKey || e.button) return;
  e.preventDefault();
  irAVista(a.dataset.enlace);
});
function volverAPerfil() {
  history.pushState({}, "", "/perfil");
  mostrarVista(true);
  window.scrollTo(0, 0);
}
$("volver-perfil").addEventListener("click", (e) => {
  e.preventDefault();
  volverAPerfil();
});
window.addEventListener("popstate", () => mostrarVista(false));
esMovil.addEventListener("change", () => mostrarVista(false));

(async () => {
  if (!(await arrancar("/perfil"))) return;
  await leerUso();
  $("aviso-uso").textContent = usoActual ? textoDeMargen(usoActual) : "";   // RF-17.18
  await cargarEstilo();
  const op = await api("/api/preferencias/opciones");
  if (op.ok) idiomasValidos = op.datos.grupos.idiomas.map((x) => x.valor);
  await cargarCvs();
  await cargarPerfil();
  await cargarEntrevista();
  mostrarVista(false);
})();

// El diseño del PDF de «Tu CV completo» (RF-13.26): el enlace lleva el diseño elegido.
const disenoMaestro = selectorDiseno((clave) => { $("maestro-pdf").href = `/api/perfil/cv.pdf?diseno=${encodeURIComponent(clave)}`; });
$("maestro-diseno").append(disenoMaestro.caja);
