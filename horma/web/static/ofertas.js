// Pantalla de Ofertas (RF-2.8, 6.5, 8.4 a 8.7, 10.6). «Qué buscas» se guarda y vuelve a buscar y puntuar;
// la vista (compatibilidad, orden y estado) se aplica aquí, en el navegador, sin pedir nada al servidor ni al modelo.
const CLAVE_VISTA = "horma.vista.recomendadas";   // la clave no cambia: conserva la vista de quien ya la guardó
const VISTA_POR_DEFECTO = { min: 40, max: 100, orden: "recientes", estado: "nuevas", propias: false, publico: false, alertas: false };
// Los cuatro chips (RF-21.25). «Añadidas por mí» y «Empleo público» son filtros del panel (S7).
const ESTADOS_VISTA = [["nuevas", "Nuevas"], ["guardadas", "Guardadas"], ["candidatura", "Con candidatura"],
                       ["descartadas", "Descartadas"]];
let guardadas = null;
let opciones = null;
let todas = [];            // lo que devuelve la API; la vista lo filtra y ordena sin volver a pedirlo
let vista = { ...VISTA_POR_DEFECTO };
let barra = null;          // barra de avance del cálculo de compatibilidad en marcha
let ultimoAvance = -1;
let dejarDeSeguir = null;
let busqueda = "";            // texto del buscador: solo filtra lo ya cargado y no se guarda
let descarteReciente = null;   // id de la última oferta descartada: su aviso queda en su sitio de la lista
const corregidas = new Set();  // recién corregidas: siguen a la vista aunque salgan del rango (RF-12.26b)
let preguntarPerfil = null;    // id de la oferta con «¿Guardarla también en tu perfil?» pendiente
let abiertas = null;       // ids de las filas desplegadas; null hasta el primer pintado (entonces, solo la primera)

function formularioCorreccion(o, alTerminar) {
  const f = nodo("form", null, "editor");
  const valor = nodo("input");
  valor.type = "number";
  valor.min = 0;
  valor.max = 100;
  valor.className = "corto";
  valor.placeholder = String(notaVista(o));
  const motivo = nodo("textarea");
  motivo.rows = 3;
  motivo.maxLength = 1000;
  motivo.placeholder = "¿Qué no encaja? (por ejemplo: «la oferta pide carné de conducir y yo no lo tengo»)";
  const informacion = nodo("textarea");   // RF-10.15: lo que no consta en su CV y vale para esta oferta
  informacion.rows = 3;
  informacion.maxLength = 1000;
  informacion.placeholder = TEXTOS.informacionAyuda;
  informacion.value = o.correccion?.informacion || "";   // enviar otra corrección no borra la que ya había
  const enviar = nodo("button", "Enviar corrección");
  const cancelar = nodo("button", "Cancelar", "secundario");
  cancelar.type = "button";
  cancelar.addEventListener("click", () => alTerminar());
  const fila = nodo("div", null, "fila");
  fila.append(enviar, cancelar);
  f.append(nodo("p", TEXTOS.corregirAyuda, "suave"), campo(TEXTOS.corregirNota, valor), campo(TEXTOS.corregirMotivo, motivo),
           campo(TEXTOS.informacionNueva, informacion), fila);
  f.addEventListener("submit", async (e) => {
    e.preventDefault();
    const cuerpo = { comentario: motivo.value.trim(), nota: valor.value === "" ? null : Number(valor.value),
                     informacion: informacion.value.trim() || null };
    const r = await api(`/api/matches/${o.id}/correccion`, { metodo: "POST", cuerpo });
    if (!r.ok) return avisar(r.estado === 422 ? TEXTOS.correccionRango : r.motivo, true);
    avisar(TEXTOS.correccionGuardada);
    corregidas.add(o.id);
    if (r.datos.informacion) preguntarPerfil = o.id;
    alTerminar();
    await cargarLista();   // la lista se reordena con su nota (RF-12.26)
  });
  return f;
}

// Tras enviar la corrección con información (RF-10.15c): ¿guardarla también en el perfil? «Sí» la deja en
// «Por resolver» de Perfil como propuesta; nada entra en el perfil hasta que ella la confirme allí.
function preguntaGuardarEnPerfil(o) {
  const caja = nodo("div", null, "editor");
  caja.setAttribute("role", "group");
  const texto = nodo("p", TEXTOS.guardarEnPerfil);
  const si = nodo("button", TEXTOS.guardarEnPerfilSi);
  const no = nodo("button", TEXTOS.guardarEnPerfilNo, "secundario");
  si.type = "button";
  no.type = "button";
  const fila = nodo("div", null, "fila");
  fila.append(si, no);
  caja.append(texto, fila);
  const cerrar = (mensaje, enlace) => {
    preguntarPerfil = null;
    texto.textContent = mensaje;
    fila.replaceChildren();
    if (enlace) {
      const a = nodo("a", TEXTOS.guardarEnPerfilEnlace);
      a.href = "/perfil";
      fila.append(a);
    }
  };
  si.addEventListener("click", async (e) => {
    e.stopPropagation();
    si.disabled = true;
    const r = await api(`/api/matches/${o.id}/informacion/perfil`, { metodo: "POST" });
    if (!r.ok) {
      si.disabled = false;
      return avisar(r.motivo, true);
    }
    cerrar(TEXTOS.guardarEnPerfilHecho, true);
  });
  no.addEventListener("click", (e) => {
    e.stopPropagation();
    cerrar(TEXTOS.soloEstaOferta, false);
  });
  return caja;
}

// «Preparar candidatura» (RF-3.7b): crea la candidatura y lleva a ella. Con una oferta «sin texto completo» el servidor
// lee antes la original (RF-13.36): se espera la lectura y su análisis, y se prepara sobre la copia privada. Si no se
// puede leer, se pide pegar el texto o la dirección, con «Seguir con el extracto» (RF-13.36b).
let sinCartaPendiente = false;   // la casilla «Sin carta» que tenía marcada al pedirle el texto
let sinTextoPendiente = null;   // la oferta del catálogo a la que seguir con su extracto

const pausa = (ms) => new Promise((f) => setTimeout(f, ms));

async function esperarCopia(r) {
  let ofertaId = r.oferta_id ?? null;
  for (let i = 0; i < 120; i++) {   // unos 6 min como mucho
    await pausa(SONDEO_MS);
    if (ofertaId === null) {
      const l = await api(`/ofertas/url/${r.importacion_id}`);
      if (!l.ok || l.datos.estado === "error") return null;
      if (l.datos.estado === "leida") ofertaId = l.datos.oferta_id;
      continue;
    }
    const p = await api("/api/ofertas/propias");
    const x = p.ok ? p.datos.find((y) => y.id === ofertaId) : null;
    if (!x || x.estado === "error") return null;
    if (x.estado === "procesada") return ofertaId;
  }
  return null;
}

function pedirTexto(o, motivo, sinCarta = false) {
  sinTextoPendiente = o;
  sinCartaPendiente = sinCarta;
  abrirAnadir();
  elegirPestanaAnadir("texto");
  const aviso = $("aviso-texto");
  aviso.className = "alerta";
  aviso.textContent = motivo;
  const b = $("seguir-extracto");
  b.textContent = TEXTOS.seguirConExtracto;
  b.hidden = false;
}

async function prepararSobre(o, repetir, conExtracto, sinCarta = false, esperar = false) {
  const r = await api("/api/candidaturas", {
    metodo: "POST", cuerpo: { oferta_id: o.id, repetir, ...(conExtracto ? { con_extracto: true } : {}),
      ...(sinCarta ? { sin_carta: true } : {}), ...(esperar ? { esperar: true } : {}) } });
  if (!r.ok) return r;
  if (r.datos.pedir_texto) return { ok: true, pedir: r.datos.pedir_texto };
  if (r.datos.leer) {
    const copia = await esperarCopia(r.datos.leer);
    if (copia === null) return { ok: true, pedir: TEXTOS.anadirUrlFallida };
    return prepararSobre({ id: copia }, repetir, false, sinCarta, esperar);
  }
  return r;
}

// «Sin carta, solo el CV» se elige al preparar, no antes (RF-21.31). Devuelve null si cierra sin elegir.
function elegirCarta(titulo) {
  return new Promise((resolver) => {
    const v = nodo("dialog", null, "ventana ventana-carta");
    v.setAttribute("aria-labelledby", "carta-titulo");
    const h = nodo("h3", titulo, "titulo-oferta");
    h.id = "carta-titulo";
    let eleccion = null;
    const boton = (texto, clase, valor) => {
      const b = nodo("button", texto, clase);
      b.type = "button";
      b.addEventListener("click", () => { eleccion = valor; v.close(); });
      return b;
    };
    const fila = nodo("div", null, "fila");
    fila.append(boton(TEXTOS.conCarta, "", false), boton(TEXTOS.sinCarta, "secundario", true),
                boton("Cancelar", "boton-texto", null));
    v.append(h, fila);
    v.addEventListener("close", () => { v.remove(); resolver(eleccion); });
    document.body.append(v);
    v.showModal();
  });
}

// «Envíala por mí» (RF-11.2): la primera vez pide el consentimiento; después prepara la candidatura, si no existe,
// y la deja para enviar. Todavía no se envía nada.
function botonEnviala(o) {
  const b = nodo("button", TEXTOS.envio.enviala, "secundario");
  b.type = "button";
  b.addEventListener("click", async (e) => {
    e.stopPropagation();
    b.disabled = true;
    const estado = await api("/api/envio");
    if (!estado.ok || (!estado.datos.consentido && !(await pedirActivacion(estado.datos, false)))) {
      if (!estado.ok) avisar(estado.motivo, true);
      b.disabled = false;
      return;
    }
    let id = o.candidatura && o.candidatura.estado !== "cerrada" ? o.candidatura.id : null;
    if (id === null) {
      const sinCarta = await elegirCarta(TEXTOS.envio.enviala);
      if (sinCarta === null) {
        b.disabled = false;
        return;
      }
      const r = await prepararSobre(o, false, false, sinCarta);
      if (r.ok && r.pedir) {
        b.disabled = false;
        return pedirTexto(o, r.pedir, sinCarta);
      }
      if (!r.ok) {
        b.disabled = false;
        return avisar(r.motivo, true);
      }
      id = r.datos.id;
    }
    const q = await api(`/api/envio/candidaturas/${id}`, { metodo: "POST" });
    if (!q.ok) {
      b.disabled = false;
      return avisar(q.motivo, true);
    }
    location.href = `/candidaturas/${id}`;
  });
  return b;
}

function accionesCandidatura(o, contenedor) {
  const sinPlan = !!usoActual && usoActual.aviso === "sin_plan";
  const esperar = !!usoActual && ["dia", "periodo", "agotadas"].includes(usoActual.aviso);
  const b = nodo("button", usoActual ? botonDePreparar(usoActual) : "Preparar candidatura", "primario-mov");
  b.type = "button";
  let repetir = false;
  const junto = usoActual ? textoJuntoAPreparar(usoActual) : "";
  b.junto = junto ? nodo("p", junto, "suave junto-preparar") : null;   // va justo debajo del botón
  b.compra = null;   // «Añadir 5 candidaturas», antes del botón (RF-19.4); sin plan, van en su aviso
  if (!sinPlan && usoActual && usoActual.compra) {
    b.compra = nodo("div", null, "acciones-ahora");
    b.compra.append(...botonesDeCompra(usoActual));
  }
  const preparar = async (boton, guardar) => {
    const sinCarta = await elegirCarta(boton === b ? boton.textContent : USO.guardarOferta);
    if (sinCarta === null) return;
    boton.disabled = true;
    const texto = boton.textContent;
    if (o.sin_texto_completo && !o.resumen_de_alerta) boton.textContent = TEXTOS.leyendoOriginal;
    const r = await prepararSobre(o, repetir, false, sinCarta, guardar);
    boton.textContent = texto;
    if (r.ok && r.pedir) {
      boton.disabled = false;
      pedirTexto(o, r.pedir, sinCarta);
      return;
    }
    if (r.ok) {
      location.href = `/candidaturas/${r.datos.id}`;
      return;
    }
    boton.disabled = false;
    avisar(r.motivo, true);
    if (r.estado === 409 && /Ya preparaste/.test(r.motivo || "") && !repetir) {
      repetir = true;
      boton.textContent = "Preparar otra igualmente";
      const a = nodo("a", "Ver cerradas", "bloque");
      a.href = "/candidaturas";
      b.after(a);
    } else if (r.estado === 409) {   // el margen cambió mientras miraba: se repinta con lo de ahora
      await leerUso();
      pintarAvisosDeUso();
      pintarLista();
    }
  };
  b.addEventListener("click", async (e) => {
    e.stopPropagation();
    if (!sinPlan) return preparar(b, esperar);
    if (contenedor.querySelector(".aviso-gratuito")) return;
    const caja = nodo("div", null, "acciones-ahora aviso-gratuito");   // RF-17.16b
    const guardar = nodo("button", USO.guardarOferta, "secundario");
    guardar.type = "button";
    guardar.addEventListener("click", (ev) => { ev.stopPropagation(); preparar(guardar, true); });
    const botones = accionesGratuito(trasCanjear);   // los de compra, el ejemplo, «Guardar» y el código
    botones.querySelector(".acciones-datos").lastElementChild.before(guardar);
    caja.append(nodo("p", USO.gratuitoOferta, "suave"), botones);
    b.after(caja);
  });
  if (sinPlan) {   // «Guardar» (RF-17.21): con margen o sin cupo no hace falta, ya lo es el botón principal (S6)
    b.guardar = nodo("button", "Guardar", "secundario");
    b.guardar.type = "button";
    b.guardar.addEventListener("click", (e) => { e.stopPropagation(); preparar(b.guardar, true); });
  }
  return b;
}

async function trasCanjear() {
  await leerUso();
  pintarAvisosDeUso();
  await retomarOLanzar();
  pintarLista();
}

// --- Vista en el navegador (RF-8.4c) -----------------------------------------------------------
function leerVista() {
  let v = { ...VISTA_POR_DEFECTO };
  try {
    const leida = JSON.parse(localStorage.getItem(CLAVE_VISTA) || "null");
    if (leida && typeof leida === "object") v = { ...v, ...leida };
  } catch (e) {
    /* sin almacenamiento o valor roto: valores por defecto */
  }
  if (v.estado === "propias") v.propias = true;
  if (v.estado === "publico") v.publico = true;
  if (!ESTADOS_VISTA.some(([valor]) => valor === v.estado)) v.estado = "nuevas";
  return v;
}

function guardarVista() {
  try {
    localStorage.setItem(CLAVE_VISTA, JSON.stringify(vista));
  } catch (e) {
    /* modo privado o datos bloqueados: la vista vale solo para esta visita */
  }
}

function estadoDe(o) {
  if (o.descartada) return "descartadas";
  if (!o.candidatura) return "nuevas";
  const c = o.candidatura;   // «Guardadas»: las ofertas guardadas sin margen (RF-17.21, S6)
  return c.preparacion === "en_espera" && c.espera === "guardada" ? "guardadas" : "candidatura";
}

// Si la oferta entra en el chip pedido (por defecto, el elegido).
function enVista(o, cual = vista.estado) {
  return estadoDe(o) === cual;
}

// Los filtros del panel que miran la lista ya cargada (S7).
function enFiltros(o) {
  return (!vista.propias || !!o.propia) && (!vista.publico || !!o.empleo_publico)
    && (!vista.alertas || !!o.alerta_portal);
}

// Las propias solo llegan si ella las incluye, y entonces se ven siempre (RF-10.6g).
function enRango(o) {
  const nota = o.nota_usuaria ?? o.nota;   // la suya manda (RF-12.26)
  return o.propia || o.sin_puntuar || (nota >= vista.min && nota <= vista.max);
}

function aLaVista(o) {
  return enRango(o) || corregidas.has(o.id);
}

function enBusqueda(o) {
  return coincideBusqueda(busqueda, [o.titulo, o.empresa, o.ubicacion]);
}

// «Más recientes» = las que llegaron a Horma hace menos, del catálogo o añadidas por ella (RF-11.32, D-034). No se usa
// la fecha de publicación: en las añadidas es texto de la web («25/11/2026», «hace 23 horas») y las mandaba al final.
function fechaOrden(o) {
  return new Date(o.creada_en || 0).getTime() || 0;
}

function notaVista(o) {
  return o.nota_usuaria ?? o.nota;
}

function ordenar(lista) {
  const porFecha = (a, b) => fechaOrden(b) - fechaOrden(a) || b.id - a.id;
  if (vista.orden === "compatibles") {   // lo puntuado primero, de más a menos nota; el resto, al final
    const nota = (o) => (o.sin_puntuar ? -1 : o.nota_usuaria ?? o.nota);   // la suya manda (RF-12.26)
    const completa = (o) => (o.faltas?.length ? 0 : 1);   // a igual nota, antes la que cumple todo (RF-12.25)
    return [...lista].sort((a, b) => nota(b) - nota(a) || completa(b) - completa(a) || porFecha(a, b));
  }
  if (vista.orden === "propias") return [...lista].sort((a, b) => !!b.propia - !!a.propia || porFecha(a, b));   // RF-11.33
  return [...lista].sort(porFecha);
}

const pintarRango = montarRango($("rango-compat"), $("nota-min"), $("nota-max"));

function pintarVista() {
  $("nota-min").value = vista.min;
  $("nota-max").value = vista.max;
  pintarRango();
  $("orden").value = vista.orden;
  $("ver-propias").checked = vista.propias;
  $("ver-publico").checked = vista.publico;
  $("ver-alertas").checked = vista.alertas;
  const deAlertas = todas.filter((o) => aLaVista(o) && o.alerta_portal).length;   // RF-11.36c
  $("ver-alertas-texto").textContent = TEXTOS.deMisAlertas(deAlertas);
  $("casilla-alertas").hidden = !deAlertas && !vista.alertas;   // sin alertas, no ocupa sitio
  const visibles = todas.filter((o) => aLaVista(o) && enFiltros(o));
  $("chips").replaceChildren(...ESTADOS_VISTA.map(([valor, texto]) => {
    const b = nodo("button", `${texto} (${visibles.filter((o) => enVista(o, valor)).length})`, "secundario chip");
    b.type = "button";
    b.dataset.estado = valor;
    b.setAttribute("aria-pressed", String(valor === vista.estado));
    b.addEventListener("click", () => mostrarVista(valor));
    return b;
  }));
  pintarFiltrosPuestos();
}

// Los filtros puestos que esconden ofertas, a la vista (RF-21.25). Los de «Qué buscas» se cuentan en su sección.
function filtrosQueEsconden(lista) {
  const puestos = [];
  if (lista.some((o) => !enRango(o))) {
    puestos.push({ texto: `Compatibilidad de ${vista.min} a ${vista.max}`, quitar: { min: 0, max: 100 } });
  }
  if (vista.propias) puestos.push({ texto: "Añadidas por mí", quitar: { propias: false } });
  if (vista.publico) puestos.push({ texto: "Empleo público", quitar: { publico: false } });
  if (vista.alertas) puestos.push({ texto: "De mis alertas", quitar: { alertas: false } });
  return puestos;
}

function pintarFiltrosPuestos() {
  const ul = $("filtros-puestos");
  const filtros = $("sin-perfil").hidden ? filtrosQueEsconden(todas) : [];
  ul.hidden = !filtros.length;
  ul.replaceChildren(...filtros.map((f) => {
    const li = nodo("li", null, "chip");
    const b = nodo("button", "Quitar", "boton-texto");
    b.type = "button";
    b.setAttribute("aria-label", `Quitar el filtro «${f.texto}»`);
    b.addEventListener("click", () => {
      Object.assign(vista, f.quitar);
      guardarVista();
      pintarLista();
    });
    li.append(nodo("span", f.texto), b);
    return li;
  }));
}

function mostrarVista(estado) {
  vista.estado = estado;
  descarteReciente = null;
  guardarVista();
  pintarLista();
}

function leerCamposVista() {
  const num = (id, defecto) => {
    const v = $(id).value.trim();
    const x = v === "" ? defecto : Number(v);
    return Number.isFinite(x) ? Math.max(0, Math.min(100, Math.round(x))) : defecto;
  };
  descarteReciente = null;
  corregidas.clear();
  vista = { min: num("nota-min", 0), max: num("nota-max", 100), orden: $("orden").value, estado: vista.estado,
            propias: $("ver-propias").checked, publico: $("ver-publico").checked, alertas: $("ver-alertas").checked };
  if (vista.min > vista.max) [vista.min, vista.max] = [vista.max, vista.min];
  guardarVista();
  pintarLista();
}

// La explicación llega con un motivo por línea (RF-12.18).
// Las de antes del 29-nov van en una sola línea y se ven como párrafo.
function pintarMotivos(caja, explicacion) {
  const lineas = (explicacion || "").split("\n");
  if (lineas.length < 2) return caja.append(nodo("p", explicacion));
  const lista = nodo("ul", null, "motivos");
  lista.append(...lineas.map((l) => nodo("li", l)));
  caja.append(lista);
}

// --- Detalle de cada oferta ----------------------------------------------------------------------
// «Te falta o no consta» (RF-21.30): los eliminatorios, lo exigido que no consta (RF-12.40) y las condiciones
// (RF-12.25), sin repetir. Con los datos de la lista, sin llamar al modelo.
function faltasDe(o) {
  const eliminatorios = (o.eliminatorios || []).map((e) => e.mensaje);
  const noConsta = (o.no_consta || []).filter((x) => !eliminatorios.some((m) => m.includes(x.requisito)))
    .map((x) => TEXTOS.tambienPide(x.requisito, x.a_medias));
  return [...new Set([...eliminatorios, ...noConsta, ...(o.faltas || [])])];
}

// A la izquierda el porqué (RF-21.30); a la derecha, una acción de color, «Ver oferta original» y «Más» (RF-21.29).
function detalle(o) {
  const cont = nodo("div", null, "detalle");
  const izq = nodo("div", null, "porque-cuerpo");
  const dch = nodo("div", null, "acciones");
  cont.append(izq);
  const pintar = () => {
    const tuya = o.nota_usuaria !== null && o.nota_usuaria !== undefined;
    izq.replaceChildren(nodo("span", tuya ? TEXTOS.loQueVioHorma(o.nota) : TEXTOS.porqueTitulo(o.nota), "etiqueta-mono"));
    if (o.sin_puntuar) {
      izq.append(nodo("p", usoActual && usoActual.aviso === "sin_plan" ? USO.sinPuntuarGratuito : TEXTOS.sinNota));
      return;
    }
    if (o.retirada) izq.append(nodo("p", o.explicacion || TEXTOS.explicacionRetirada, "suave"));
    else pintarMotivos(izq, o.explicacion);
    const faltan = faltasDe(o);
    if (faltan.length) {
      const lista = nodo("ul", null, "faltan");
      lista.append(...faltan.map((f) => nodo("li", f)));
      izq.append(nodo("span", TEXTOS.teFalta, "etiqueta-mono"), lista);
    }
    if (!o.retirada && (o.cita_perfil || o.cita_oferta)) {
      const citas = nodo("details", null, "citas-porque");
      citas.append(nodo("summary", TEXTOS.deDondeSale));
      if (o.cita_perfil) citas.append(nodo("p", `De tu perfil: «${o.cita_perfil}»`, "suave"));
      if (o.cita_oferta) citas.append(nodo("p", `De la oferta: «${o.cita_oferta}»`, "suave"));
      izq.append(citas);
    }
    if (o.desfasado) izq.append(nodo("p", TEXTOS.desfasada, "suave"));
    if (o.correccion) {
      const c = o.correccion;
      if (c.comentario && !tuya) izq.append(nodo("p", `Tu corrección: ${c.comentario}`, "origen"));   // con nota, en la fila
      if (c.informacion) izq.append(nodo("p", TEXTOS.informacionTuya(c.informacion), "origen"));
    }
  };
  pintar();
  cont.append(dch);

  const original = nodo("button", "Ver oferta original", "secundario");
  original.type = "button";
  original.addEventListener("click", (e) => { e.stopPropagation(); verOriginal(o.id); });
  const mas = nodo("details", null, "mas-acciones");   // «Más» usa el Plegable de la guía (RF-20.16)
  const resumen = nodo("summary", "Más");
  const menu = nodo("div", null, "acciones-mas");
  mas.append(resumen, menu);
  const descarte = botonDescartar(o);
  const enMas = [];   // lo que va a «Más», en este orden

  if (o.sin_puntuar) {
    dch.append(botonPuntuarAhora(o), original);
    if (descarte && !o.descartada) enMas.push(descarte);
  } else {
    const corregir = nodo("button", "Corregir explicación", "secundario");
    corregir.type = "button";
    corregir.addEventListener("click", (e) => {
      e.stopPropagation();
      corregir.hidden = true;
      mas.open = false;
      const f = formularioCorreccion(o, () => {
        f.remove();
        corregir.hidden = false;
        resumen.focus();
      });
      izq.append(f);
      f.querySelector("input").focus();
    });
    if (preguntarPerfil === o.id) izq.append(preguntaGuardarEnPerfil(o));
    const enviala = o.descartada ? [] : accionCandidatura(o, dch);
    dch.append(original);
    enMas.push(...enviala.slice(0, -1), ...(descarte && !o.descartada ? [descarte] : []), corregir, ...enviala.slice(-1));
    if (o.nota_usuaria !== null && o.nota_usuaria !== undefined) enMas.push(botonQuitarNota(o));
  }
  if (descarte && o.descartada) dch.append(descarte);   // «Recuperar», a la vista
  menu.append(...enMas);
  if (enMas.length) dch.append(mas);
  return cont;
}

// «Quitar mi valoración» (RF-12.26, D-118 y D-128): borra su corrección y vuelve la de Horma.
function botonQuitarNota(o) {
  const b = nodo("button", TEXTOS.quitarNota, "secundario");
  b.type = "button";
  b.addEventListener("click", async (e) => {
    e.stopPropagation();
    b.disabled = true;
    const r = await api(`/api/matches/${o.id}/correccion`, { metodo: "DELETE" });
    if (!r.ok) {
      b.disabled = false;
      return avisar(r.motivo, true);
    }
    corregidas.add(o.id);
    await cargarLista();
  });
  return b;
}

// «Puntuar ahora» (RF-8.5e): puntúa solo esta oferta. En el gratuito sin paquete no está (RF-17.11b); sin margen,
// desactivado con su mensaje desde que se abre la oferta (RF-17.18).
function botonPuntuarAhora(o) {
  if (usoActual && usoActual.aviso === "sin_plan") return accionesGratuito(trasCanjear);
  const caja = nodo("div", null, "acciones-ahora");
  const b = nodo("button", "Puntuar ahora");
  b.type = "button";
  const aviso = nodo("p", "", "suave");
  aviso.setAttribute("role", "status");
  const agotadas = () => { b.disabled = true; aviso.textContent = TEXTOS.presupuesto; };
  if (usoActual && !usoActual.puntuar_ahora) {
    b.disabled = true;
    aviso.textContent = textoDeMargen(usoActual);
  }
  b.addEventListener("click", async (e) => {
    e.stopPropagation();
    b.disabled = true;
    aviso.textContent = "Calculando…";
    const r = await api(`/api/matches/${o.id}/puntuar`, { metodo: "POST" });
    if (r.estado === 429) return agotadas();
    if (!r.ok) {
      b.disabled = false;
      aviso.textContent = "";
      return avisar(r.motivo, true);
    }
    seguirTarea(r.datos.tarea_id, (p) => { aviso.textContent = `Calculando… ${p} %`; }, async (t) => {
      if (t.estado === "error") {
        b.disabled = false;
        aviso.textContent = TEXTOS.errorPuntuar;
        return;
      }
      await cargarLista();
    });
  });
  caja.append(b, aviso);
  return caja;
}

// Estado de la candidatura (RF-8.6): con una abierta, «Ver candidatura» sustituye a «Preparar candidatura».
// Pone el botón de color en `contenedor` y devuelve lo que va a «Más»: «Guardar», si cabe, y «Envíala por mí».
function accionCandidatura(o, contenedor) {
  const c = o.candidatura;
  if (c && c.estado !== "cerrada") {
    const a = nodo("a", "Ver candidatura", "boton");
    a.href = `/candidaturas/${c.id}`;
    contenedor.append(a);
    return [botonEnviala(o)];
  }
  const preparar = accionesCandidatura(o, contenedor);
  contenedor.append(preparar);
  if (preparar.junto) preparar.after(preparar.junto);
  if (preparar.compra) preparar.before(preparar.compra);
  return [...(preparar.guardar ? [preparar.guardar] : []), botonEnviala(o)];
}

// «Descartar» (RF-8.6b) y «Recuperar» (RF-8.6d). Una oferta con candidatura abierta no se descarta.
function botonDescartar(o) {
  if (o.descartada) {
    const b = nodo("button", "Recuperar", "secundario");
    b.type = "button";
    b.addEventListener("click", (e) => { e.stopPropagation(); recuperar(o); });
    return b;
  }
  if (o.candidatura && o.candidatura.estado !== "cerrada") return null;
  const b = nodo("button", "Descartar", "secundario");
  b.type = "button";
  b.addEventListener("click", async (e) => {
    e.stopPropagation();
    b.disabled = true;
    const r = await api(`/api/descartes/${o.id}`, { metodo: "PUT" });
    if (!r.ok) {
      b.disabled = false;
      return avisar(r.motivo, true);
    }
    o.descartada = true;
    descarteReciente = vista.estado === "descartadas" ? null : o.id;   // en «Descartadas» la fila ya se queda
    pintarLista();
  });
  return b;
}

async function recuperar(o) {
  const r = await api(`/api/descartes/${o.id}`, { metodo: "DELETE" });
  if (!r.ok) return avisar(r.motivo, true);
  o.descartada = false;
  descarteReciente = null;
  pintarLista();
}

// «Oferta descartada. Deshacer»: sin confirmar antes (RF-8.6b). El aviso ocupa el lugar de la oferta,
// destacado, hasta que se deshace, se cierra o se cambia la vista.
function filaDescartada(o) {
  const deshacer = nodo("button", "Deshacer");
  deshacer.type = "button";
  deshacer.addEventListener("click", () => recuperar(o));
  const cerrar = nodo("button", "Cerrar", "secundario");
  cerrar.type = "button";
  cerrar.addEventListener("click", () => { descarteReciente = null; pintarLista(); });
  const fila = nodo("div", null, "fila");
  fila.append(nodo("strong", `Oferta descartada. ${o.titulo || "Sin título"}`), deshacer, cerrar);
  fila.setAttribute("role", "status");
  const li = nodo("li", null, "fila-descarte");
  li.append(fila);
  return li;
}

// La tarjeta (RF-21.27): título, empresa y lugar; la nota con su palabra; el primer motivo; y, si constan, sueldo y
// fecha. Lo que la oferta no dice no ocupa sitio; lo de RF-21.28 no se pliega nunca.
function tarjeta(o) {
  const li = nodo("li", null, "tarjeta-oferta");   // abierta, el detalle ya dice el motivo y lo que falta
  li.id = `oferta-${o.id}`;
  const cabecera = nodo("div", null, "tarjeta-cabecera");
  const quien = nodo("div");
  quien.append(nodo("h2", o.titulo || "Sin título", "titulo-oferta"));   // el enlace de origen va en «Ver oferta original»
  // «Presencial · Rota»: la modalidad y, a su lado, el municipio que dice la oferta (o, si no, el país).
  const sitio = o.ubicacion || (String(o.pais || "").toLowerCase() === "remoto" ? null : nombrePais(o.pais));
  const donde = [o.empresa, nombreModalidad(o.modalidad), sitio].filter(Boolean).join(" · ");
  if (donde) quien.append(nodo("p", donde, "suave"));
  if (o.atribucion) quien.append(nodo("p", o.atribucion, "suave"));   // cita de la fuente (RF-5.5d)
  const chevron = nodo("button", null, "chevron");
  chevron.type = "button";
  chevron.setAttribute("aria-label", `Ver por qué: ${o.titulo || "oferta sin título"}`);
  cabecera.append(quien, chevron);
  li.append(cabecera);

  const linea = (texto, clase = "") => li.append(nodo("p", texto, `linea-compat ${clase}`.trim()));
  if (o.sin_puntuar) {
    li.append(nodo("em", TEXTOS.sinCompatibilidad, "suave"));
  } else {
    const barraCompat = nodo("div", null, "barra-compat");
    barraCompat.setAttribute("role", "meter");
    barraCompat.setAttribute("aria-valuenow", String(notaVista(o)));
    barraCompat.setAttribute("aria-valuemin", "0");
    barraCompat.setAttribute("aria-valuemax", "100");
    barraCompat.setAttribute("aria-label", "Compatibilidad");
    const relleno = nodo("span");
    relleno.style.width = `${Math.max(0, Math.min(100, notaVista(o)))}%`;   // por CSSOM: la CSP no permite style= en el HTML
    barraCompat.append(relleno);
    const nota = nodo("div", null, "nota");
    nota.append(barraCompat, nodo("span", String(notaVista(o)), "numero"));
    li.append(nota);
    // Orden (RF-6.5c): veredicto, el primer motivo, condiciones, y lo suyo junto al final.
    if (o.veredicto) linea(o.veredicto, "veredicto");
    const motivo = (o.explicacion || "").split("\n")[0];
    if (motivo) li.append(nodo("p", motivo, "motivo"));
    if (o.faltas?.length) linea(o.faltas.join(" · "), "linea-falta");
    for (const e of o.eliminatorios || []) linea(e.mensaje, "linea-falta");   // RF-13.23
    if (o.pide_menos) linea(TEXTOS.pideMenos);
    if (o.nota_usuaria !== null && o.nota_usuaria !== undefined) {   // las dos notas y su motivo, sin abrir nada
      linea(TEXTOS.tuNota(o.nota_usuaria, o.nota));
      if (o.correccion?.comentario) linea(o.correccion.comentario);
    }
  }
  if (o.cuenta_propia) linea(TEXTOS.cuentaPropia);   // D-323
  if (o.aviso_auditor) li.append(nodo("p", o.aviso_auditor, "estado error bloque"));

  const datos = [o.salario, o.fecha_publicacion ? `Publicada: ${fecha(o.fecha_publicacion)}` : null].filter(Boolean);
  if (datos.length) li.append(nodo("p", datos.join(" · "), "datos-oferta"));
  const estado = (texto, clase = "") => li.append(nodo("span", texto, `estado ${clase} bloque`));
  if (o.empleo_publico) estado(TEXTOS.empleoPublico);
  if (o.sin_texto_completo) estado(TEXTOS.sinTextoCompleto, "apagado");
  if (o.alerta_portal) estado(TEXTOS.deAlerta(o.alerta_portal), "bien");
  if (o.resumen_de_alerta && !o.url) estado(TEXTOS.sinEnlaceAlerta(o.alerta_portal), "apagado");
  if (o.propia) {   // las que añade la usuaria llevan su marca y lo que Horma vio en ellas (RF-5.3e)
    estado(o.analizada_en ? `${TEXTOS.anadidaPorTi} · analizada el ${fecha(o.analizada_en)}` : TEXTOS.anadidaPorTi, "bien");   // sin fecha, sin raya
    if (o.fuente_desconocida) estado(textoFuenteDesconocida(o), "apagado");
  }
  if (o.candidatura) {   // el estado, siempre con texto (RF-6.7e)
    estado(`Candidatura: ${estadoVisible(o.candidatura.estado, o.candidatura.preparacion, o.candidatura.espera)}`);
  }

  const det = nodo("div", null, "tarjeta-detalle");
  det.id = `detalle-${o.id}`;
  det.append(detalle(o));
  chevron.setAttribute("aria-controls", det.id);
  li.append(det);
  const alternar = (abrir) => {
    det.hidden = !abrir;
    li.dataset.abierta = abrir ? "si" : "no";
    chevron.setAttribute("aria-expanded", String(abrir));
    if (abrir) abiertas.add(o.id);
    else abiertas.delete(o.id);
  };
  chevron.addEventListener("click", (e) => {
    e.stopPropagation();
    alternar(det.hidden);
  });
  // Clic en la tarjeta; los de dentro (enlaces, botones, campos) y el detalle no la pliegan.
  li.addEventListener("click", (e) => {
    if (e.target.closest("a, button, input, select, textarea, label, .tarjeta-detalle")) return;
    alternar(det.hidden);
  });
  alternar(abiertas.has(o.id));
  return li;
}

// --- Lista --------------------------------------------------------------------------------------
function pintarLista() {
  pintarVista();
  const lista = ordenar(todas.filter((o) => aLaVista(o) && enFiltros(o) && enVista(o) && enBusqueda(o)));
  if (abiertas === null) abiertas = new Set(lista.slice(0, 1).map((o) => o.id));   // la primera, abierta
  // La oferta recién descartada sigue en su sitio como aviso; no cuenta como oferta.
  const conAviso = descarteReciente === null ? lista
    : ordenar(todas.filter((o) => (aLaVista(o) && enFiltros(o) && enVista(o)) || (o.id === descarteReciente && o.descartada)));
  $("filas").replaceChildren(...conAviso.map((o) => (o.id === descarteReciente && o.descartada ? filaDescartada(o) : tarjeta(o))));
  $("calificar-todas").hidden = !todas.some((o) => o.sin_puntuar && !o.descartada) || barra !== null || !$("sin-perfil").hidden
    || (!!usoActual && !usoActual.puntuar_ahora);
  $("vacio").hidden = lista.length > 0 || conAviso.length > 0;
  // RF-10.14q: si los puestos marcados dejan la lista sin nada, se dice por qué y qué hacer.
  $("vacio").textContent = !todas.length && puestos.some((p) => p.marcado) ? TEXTOS.listaVaciaPorPuestos : "Ninguna oferta cumple estos filtros.";
  // RF-20.5, 7: si están en otro chip, decir dónde y llevar a ellas.
  const conCandidatura = vista.estado === "nuevas" ? todas.filter((o) => aLaVista(o) && enFiltros(o) && enVista(o, "candidatura") && enBusqueda(o)).length : 0;
  if (!lista.length && conCandidatura) {
    const verlas = nodo("button", "Verlas", "secundario");
    verlas.type = "button";
    verlas.addEventListener("click", () => mostrarVista("candidatura"));
    $("vacio").replaceChildren(nodo("span", `No hay ofertas nuevas. Tienes ${conCandidatura} con candidatura. `), verlas);
  }
  $("filas").hidden = conAviso.length === 0;
  const pendientes = todas.filter((o) => o.sin_puntuar && !o.descartada).length;
  const n = lista.length === 1 ? "1 oferta" : `${lista.length} ofertas`;
  $("contador").textContent = pendientes ? `${n} · ${pendientes} sin compatibilidad en total` : n;
  // RF-17.13: lo que Horma hace sola se ha acabado por hoy, sin mensaje de bloqueo.
  $("sola-tope").textContent = pendientes && usoActual && usoActual.puntuar_sola_agotado && !usoActual.margen
    ? USO.masManana : "";
}

function pintarAvisosDeUso() {
  $("aviso-tope").textContent = usoActual ? textoDeMargen(usoActual) : "";
}

async function cargarLista(respuesta = null) {
  const r = respuesta || await api("/api/recomendaciones");
  if (!r.ok) return avisar(r.motivo, true);
  todas = r.datos.recomendaciones;
  pintarLista();
}

// --- Compatibilidad sin botón y avance (RF-8.5, RF-8.7) ------------------------------------------------
function frasePorError(t) {
  return /tope de coste/i.test(t.motivo || "") ? TEXTOS.errorPresupuesto : TEXTOS.errorPuntuacion;
}

// Sigue una tarea de puntuar: barra con su %, y la lista se recarga cada vez que sube (llegan por tandas).
function seguirPuntuacion(tareaId) {
  if (dejarDeSeguir) dejarDeSeguir();
  if (!barra) barra = barraAvance($("avance"), "Calculando la compatibilidad de las ofertas", false, DURACION_TIPICA_S.compatibilidad);
  barra.vincular(`horma:avance:puntuar:${tareaId}`);   // al volver de otra pestaña no retrocede (RF-10.8c)
  ultimoAvance = 0;   // la lista ya está pintada: solo se vuelve a pedir con una tanda nueva (RF-10.22b)
  dejarDeSeguir = seguirTarea(tareaId, async (p) => {
    if (barra) barra.poner(p);
    if (p > ultimoAvance) {
      ultimoAvance = p;
      await cargarLista();
    }
  }, async (t) => {
    if (barra) barra.quitar();
    barra = null;
    dejarDeSeguir = null;
    await leerUso();
    pintarAvisosDeUso();
    await cargarLista();
    if (t.estado === "error") avisar(frasePorError(t), true);
    else if (repetirPuntuacion) {
      repetirPuntuacion = false;
      await lanzarPuntuacion("buscar");
    }
  });
}

// Al abrir, o al guardar «Qué buscas»: Horma decide si hay que puntuar y lo hace sola.
async function lanzarPuntuacion(motivo) {
  const r = await api("/api/recomendar", { metodo: "POST", cuerpo: { motivo } });
  if (!r.ok) return avisar(r.motivo, true);
  if (r.datos.motivo === "sin_perfil") return mostrarSinPerfil();
  if (r.datos.motivo === "presupuesto") $("aviso-tope").textContent = usoActual && textoDeMargen(usoActual) || TEXTOS.presupuesto;
  if (r.datos.tarea_id) seguirPuntuacion(r.datos.tarea_id);
  return r.datos;
}

// «Calificar todas»: calcula ya la compatibilidad de todas las que faltan, sin esperar a la hora de margen.
$("calificar-todas").addEventListener("click", async () => {
  const b = $("calificar-todas");
  b.disabled = true;
  const d = await lanzarPuntuacion("buscar");
  b.disabled = false;
  if (d && d.motivo === "sin_pendientes") avisar(TEXTOS.nadaQueCalificar);
  pintarLista();
});

async function retomarOLanzar() {
  const r = await api("/api/tareas/activas?tipo=recomendar");
  if (r.ok && r.datos.tareas.length) return seguirPuntuacion(r.datos.tareas[0].id);   // RF-8.7b
  await lanzarPuntuacion("abrir");
}

// --- «Qué buscas» (RF-8.4) ---------------------------------------------------------------------
let puestos = [];     // {valor, porque, tambien, n, marcado}: los sugeridos y los que escribe ella (RF-9.3b)
let excluidos = [];
let lugares = [];     // {texto, tipo, codigo}: los que ha elegido (RF-14.31)

function casillaPuesto(p) {
  const l = nodo("label", null, "casilla casilla-puesto");
  const i = nodo("input");
  i.type = "checkbox";
  i.value = p.valor;
  i.checked = p.marcado;
  i.addEventListener("change", () => { p.marcado = i.checked; });
  const texto = nodo("span", `${p.valor} (${p.n})`);
  if (p.porque) texto.append(nodo("span", p.porque, "dato-puesto"));
  // RF-12.4d: sus otras formas, sin editar; la API solo las da en los marcados.
  if (p.tambien?.length) texto.append(nodo("span", `También busco: ${p.tambien.join(", ")}`, "dato-puesto"));
  l.append(i, texto);
  return l;
}

// Cuántos filtros tiene puestos cada sección del panel (RF-21.26).
function contarFiltros() {
  for (const s of document.querySelectorAll(".seccion-filtros")) {
    let n = s.querySelectorAll("input[type=checkbox]:checked:not(#incluir-propias)").length
      + s.querySelectorAll(".terminos > li:not(.suave)").length;
    if (s.querySelector("#sueldo-minimo")?.value) n += 1;
    const marca = s.querySelector("[data-cuenta]");
    marca.textContent = String(n);
    marca.hidden = !n;
  }
}
$("formulario-busca").addEventListener("change", contarFiltros);
$("formulario-busca").addEventListener("click", contarFiltros);

// El panel tapa la página: lo que pasa mientras está abierto se dice también dentro.
function avisarBusca(texto, esError) {
  avisar(texto, esError);
  const a = $("aviso-busca");
  a.className = esError ? "error" : "suave";
  a.textContent = texto || "";
}

function abrirFiltros() {
  $("aviso-busca").textContent = "";
  if (!$("que-buscas").open) $("que-buscas").showModal();
}
$("abrir-filtros").addEventListener("click", abrirFiltros);
$("cerrar-filtros").addEventListener("click", () => $("que-buscas").close());
window.addEventListener("hashchange", () => { if (location.hash === "#que-buscas") abrirFiltros(); });
$("que-buscas").addEventListener("close", () => {
  if (location.hash === "#que-buscas") history.replaceState(null, "", location.pathname + location.search);
});

function pintarPuestos() {
  const caja = $("casillas-puestos");
  caja.replaceChildren();
  if (puestos.length > 2) {
    const masivo = nodo("div", null, "masivo");
    for (const [texto, valor] of [["Seleccionar todo", true], ["Quitar selección", false]]) {
      const b = nodo("button", texto, "secundario enlace");
      b.type = "button";
      b.addEventListener("click", () => { for (const p of puestos) p.marcado = valor; pintarPuestos(); });
      masivo.append(b);
    }
    caja.append(masivo);
  }
  if (!puestos.length) caja.append(nodo("p", "Aún no hay puestos: súbelos tú abajo o sube un CV para que Horma los proponga.", "suave"));
  caja.append(...puestos.map(casillaPuesto));
}

function pintarExcluidos() {
  const ul = $("lista-excluidos");
  ul.replaceChildren();
  if (!excluidos.length) ul.append(nodo("li", "Ninguno: no se excluye nada.", "suave"));
  excluidos.forEach((t, i) => {
    const li = nodo("li");
    const quitar = nodo("button", "Quitar", "secundario");
    quitar.type = "button";
    quitar.setAttribute("aria-label", `Quitar el término «${t}»`);
    quitar.addEventListener("click", () => { excluidos.splice(i, 1); pintarExcluidos(); });
    li.append(nodo("span", t), quitar);
    ul.append(li);
  });
  contarFiltros();
}

function pintarLugares() {
  const ul = $("lista-lugares");
  ul.replaceChildren();
  if (!lugares.length) ul.append(nodo("li", "Ninguno: no se filtra por lugar.", "suave"));
  lugares.forEach((l, i) => {
    const li = nodo("li");
    const quitar = nodo("button", "Quitar", "secundario");
    quitar.type = "button";
    quitar.setAttribute("aria-label", `Quitar el lugar «${l.texto}»`);
    quitar.addEventListener("click", () => { lugares.splice(i, 1); pintarLugares(); guardarLugares(); });
    li.append(nodo("span", l.texto), quitar);
    ul.append(li);
  });
  contarFiltros();
}

function elegirLugar(l) {
  if (!lugares.some((x) => x.tipo === l.tipo && x.codigo === l.codigo)) {
    lugares.push({ texto: l.nombre, tipo: l.tipo, codigo: l.codigo });
  }
  pintarLugares();
}

// D-192: añadir o quitar un lugar se guarda y se aplica al momento; solo los lugares, no lo demás a medias.
let colaLugares = Promise.resolve();   // de uno en uno, para que el último cambio sea el que queda
let repetirPuntuacion = false;         // había un cálculo en marcha con los lugares de antes
function guardarLugares() {
  const elegidos = lugares.map(({ texto, tipo, codigo }) => ({ texto, tipo, codigo }));
  colaLugares = colaLugares.then(async () => {
    const r = await api("/api/preferencias", { metodo: "PUT", cuerpo: { ...guardadas, lugares: elegidos } });
    if (!r.ok) return avisarBusca(r.motivo, true);
    guardadas = r.datos;
    avisarBusca("Guardado.");
    await cargarLista();
    const d = await lanzarPuntuacion("buscar");
    if (d && d.motivo === "en_marcha") repetirPuntuacion = true;
  });
  return colaLugares;
}

// RF-14.32: lo reconocido entra; lo ambiguo pide elegir entre opciones; lo que no se reconoce avisa. Nada se adivina.
async function reconocerLugares() {
  const entrada = $("nuevo-lugar");
  const q = entrada.value.trim();
  if (!q) return;
  const r = await api(`/api/preferencias/lugares?q=${encodeURIComponent(q)}`);
  if (!r.ok) return avisarBusca(r.motivo, true);
  const dudas = $("dudas-lugares");
  dudas.replaceChildren();
  const antes = lugares.length;
  for (const x of r.datos.lugares) {
    if (x.estado === "reconocido") { elegirLugar(x.lugar); continue; }
    const duda = nodo("div");
    if (x.estado === "opciones") {
      duda.append(nodo("p", `«${x.texto}»: ¿cuál?${x.hay_mas ? " Hay más: escribe también la provincia, p. ej. «Santiago (A Coruña)»." : ""}`));
      const botones = nodo("div", null, "masivo");
      for (const o of x.opciones) {
        const b = nodo("button", o.nombre, "secundario");
        b.type = "button";
        b.addEventListener("click", () => { elegirLugar(o); duda.remove(); guardarLugares(); });
        botones.append(b);
      }
      duda.append(botones);
    } else {
      duda.append(nodo("p", `«${x.texto}»: no reconocido. Escribe un municipio, una comarca de Cataluña, una provincia, una comunidad, un país o «remoto». Las demás comarcas, todavía no.`, "suave"));
    }
    dudas.append(duda);
  }
  entrada.value = "";
  if (lugares.length > antes) await guardarLugares();
}

function anadirTermino(entrada, lista, alAnadir) {
  const t = entrada.value.trim().replace(/\s+/g, " ");
  if (!t) return;
  if (!lista.some((x) => (x.valor || x).toLowerCase() === t.toLowerCase())) alAnadir(t);
  entrada.value = "";
  entrada.focus();
}

$("anadir-puesto").addEventListener("click", () => anadirTermino($("nuevo-puesto"), puestos, (t) => {
  puestos.push({ valor: t, n: 0, marcado: true });
  pintarPuestos();
}));
$("anadir-excluido").addEventListener("click", () => anadirTermino($("nuevo-excluido"), excluidos, (t) => {
  excluidos.push(t);
  pintarExcluidos();
}));
// Autocompletar: títulos reales de las ofertas que contienen lo que va escribiendo.
let esperaTitulos = null;
$("nuevo-puesto").addEventListener("input", () => {
  clearTimeout(esperaTitulos);
  esperaTitulos = setTimeout(async () => {
    const q = $("nuevo-puesto").value.trim();
    if (q.length < 2) return $("titulos-puestos").replaceChildren();
    const r = await api(`/api/preferencias/titulos?q=${encodeURIComponent(q)}`);
    if (!r.ok) return;
    $("titulos-puestos").replaceChildren(...r.datos.titulos.map((t) => { const o = nodo("option"); o.value = t; return o; }));
  }, 200);
});
$("anadir-lugar").addEventListener("click", reconocerLugares);
for (const [id, boton] of [["nuevo-puesto", "anadir-puesto"], ["nuevo-excluido", "anadir-excluido"],
                           ["nuevo-lugar", "anadir-lugar"]]) {
  $(id).addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); $(boton).click(); } });
}

const DICHAS = [["contratos", "solo_contrato_dicho"], ["jornadas", "solo_jornada_dicha"]];

function pintarQueBuscas() {
  puestos = (opciones.puestos || []).map((p) => ({ ...p }));
  for (const t of guardadas.puestos || []) {   // los que ella escribió y ya no son sugeridos
    if (!puestos.some((p) => p.valor === t)) puestos.push({ valor: t, n: 0, marcado: true });
  }
  excluidos = [...(guardadas.excluidos || [])];
  lugares = (guardadas.lugares || []).map((l) => ({ ...l }));
  $("dudas-lugares").replaceChildren();
  pintarPuestos();
  pintarExcluidos();
  pintarLugares();
  // Cada sección del panel dice en `data-grupos` cuáles de los grupos lleva (RF-21.26).
  for (const caja of document.querySelectorAll("[data-grupos]")) {
    for (const viejo of caja.querySelectorAll(":scope > [data-grupo]:not(.grupo-puestos)")) viejo.remove();
    for (const clave of caja.dataset.grupos.split(" ")) {
      const [, titulo] = GRUPOS.find(([c]) => c === clave);
      caja.append(grupoCasillas(clave, titulo, opciones.grupos[clave] || [], guardadas[clave] || [],
                                { origen: (guardadas.origen || {})[clave] }));
    }
  }
  // RF-14.41: «solo las que lo dicen», fuera de las casillas del grupo para que «Seleccionar todo» no la toque.
  for (const [clave, campo] of DICHAS) {
    const l = nodo("label", null, "casilla solo-dicho");
    const i = nodo("input");
    i.type = "checkbox";
    i.id = campo;
    i.checked = !!guardadas[campo];
    l.append(i, nodo("span", "Solo las que lo dicen"));
    document.querySelector(`[data-grupo="${clave}"]`).append(l);
  }
  $("solo-remoto").checked = guardadas.solo_remoto;
  $("solo-salario").checked = guardadas.solo_salario;
  $("incluir-propias").checked = guardadas.incluir_propias !== false;
  $("sueldo-minimo").value = guardadas.sueldo_minimo === null ? "" : guardadas.sueldo_minimo;
  const vacio = GRUPOS.every(([clave]) => !(guardadas[clave] || []).length) && !puestos.length && !lugares.length;
  contarFiltros();
  // Abierto desde «#que-buscas» o si aún no hay nada guardado.
  if (location.hash === "#que-buscas" || (vacio && $("sin-perfil").hidden)) abrirFiltros();
}

$("formulario-busca").addEventListener("submit", async (e) => {
  e.preventDefault();
  if ($("nuevo-lugar").value.trim()) await reconocerLugares();   // lo escrito sin pulsar «Añadir» también cuenta
  const nuevas = { ...guardadas };
  for (const [clave] of GRUPOS) nuevas[clave] = marcadas(document.querySelector(`[data-grupo="${clave}"] > .casillas`));
  for (const [, campo] of DICHAS) nuevas[campo] = $(campo).checked;
  nuevas.familias = [];   // el área ya no se elige: lo que hubiera guardado deja de filtrar
  nuevas.puestos = puestos.filter((p) => p.marcado).map((p) => p.valor);
  nuevas.excluidos = [...excluidos];
  nuevas.lugares = lugares.map(({ texto, tipo, codigo }) => ({ texto, tipo, codigo }));
  nuevas.solo_remoto = $("solo-remoto").checked;
  nuevas.solo_salario = $("solo-salario").checked;
  nuevas.incluir_propias = $("incluir-propias").checked;
  const sueldo = $("sueldo-minimo").value.trim();
  nuevas.sueldo_minimo = sueldo === "" ? null : Number(sueldo);
  corregidas.clear();
  $("guardar-busca").disabled = true;
  const r = await api("/api/preferencias", { metodo: "PUT", cuerpo: nuevas });
  $("guardar-busca").disabled = false;
  if (!r.ok) return avisarBusca(r.estado === 422 ? "Revisa el sueldo mínimo (un número positivo) y que puestos y términos no pasen de 80 letras." : r.motivo, true);
  guardadas = r.datos;
  avisarBusca("Guardado.");
  $("que-buscas").close();   // la barra y la lista, a la vista
  pintarEnvio();   // RF-11.3: la copia de la regla no cambia sin su sí
  const espera = barraAvance($("avance"), "Buscando ofertas y calculando su compatibilidad", true);   // para que no parezca bloqueada
  try {
    await cargarLista();
    await lanzarPuntuacion("buscar");   // sin esperar a la hora (RF-8.5)
  } finally {
    espera.quitar();
  }
});

// La vista cambia en el navegador: ninguna petición (RF-8.4c).
for (const id of ["nota-min", "nota-max", "orden", "ver-propias", "ver-publico", "ver-alertas"]) $(id).addEventListener("change", leerCamposVista);
$("vista").addEventListener("submit", (e) => e.preventDefault());
$("busqueda").addEventListener("input", () => { busqueda = $("busqueda").value; pintarLista(); });

// Entradilla: si el perfil tiene titular, va detrás de dos puntos (RF-6.5).
async function pintarTitular() {
  const r = await pedirPerfil();
  const titular = r.ok && r.datos.perfil && r.datos.perfil.titular && r.datos.perfil.titular.valor;
  if (titular) $("entradilla").textContent = `Ofertas ya revisadas, sin fraudes ni ofertas fantasma, para tu perfil: ${titular}`;
}

// Sin perfil (RF-10.6c): ni lista en blanco ni filtros; un texto y un botón a Perfil.
function mostrarSinPerfil() {
  $("sin-perfil-texto").textContent = TEXTOS.sinPerfil;
  $("sin-perfil-boton").textContent = TEXTOS.sinPerfilBoton;
  $("sin-perfil").hidden = false;
  if ($("que-buscas").open) $("que-buscas").close();
  for (const id of ["entradilla", "busqueda", "abrir-filtros", "orden", "chips", "filtros-puestos", "filas", "vacio",
                    "contador", "calificar-todas"]) {
    const el = $(id);
    if (el) el.hidden = true;
  }
  const leer = document.querySelector("details.leer");
  if (leer) leer.hidden = true;
}

// --- «+ Añadir oferta» (RF-10.6b): ventana con la dirección o el texto; la oferta sale en la lista -------------
const SONDEO_MS = 3000;
const SONDEOS_SIN_TAREA = 40;   // unos 2 min sin que empiece el análisis: se deja de esperar
const CLAVE_LECTURA = "horma:lectura-url";   // id de la lectura por URL en curso: sobrevive a cambiar de pantalla
let lecturaBarra = null;
let sondeoAnadidas = null;
let lote = new Map();           // id de oferta añadida → { pct, fin, sinTarea }
let barraAnadidas = null;       // { n, barra }
function avisarUrl(texto, error) {
  const a = $("aviso-url");
  a.textContent = texto;
  a.className = error ? "alerta" : "suave";
}

// Qué añadidas se siguen al volver a Ofertas: las que aún se analizan, las que esperan su nota y, mientras se puntúa,
// las ya analizadas que todavía no están en la lista (sin esto, la barra y la oferta «desaparecían» al cambiar de pantalla).
function anadidasPorRetomar(propias, todas, puntuando) {
  return propias.filter((x) => {
    const fila = todas.find((o) => o.id === x.id);
    if (x.estado === "pendiente") return true;
    if (fila) return fila.sin_puntuar && !fila.descartada;
    return x.estado === "procesada" && puntuando;
  }).map((x) => x.id);
}

// Barra «Analizando la oferta · N %». La lista se recarga en cada consulta, así la oferta aparece
// en cuanto está analizada, y se sigue hasta que tiene su compatibilidad (o ya no se va a calcular).
function seguirAnadida(id) {
  if (id === null || id === undefined) return;
  if (lote.has(id)) return;   // la lectura retomada y la lista de añadidas pueden pedir la misma
  lote.set(id, { pct: 0, fin: false, sinTarea: 0 });
  sondearAnadidas();
}

function pintarBarraAnadidas() {
  if (!lote.size) {
    if (barraAnadidas) barraAnadidas.barra.quitar();
    barraAnadidas = null;
    return;
  }
  if (barraAnadidas && barraAnadidas.n !== lote.size) {   // el texto cambia entre singular y plural
    barraAnadidas.barra.quitar();
    barraAnadidas = null;
  }
  if (!barraAnadidas) {
    const texto = lote.size === 1 ? "Analizando la oferta" : "Analizando las ofertas añadidas";
    barraAnadidas = { n: lote.size, barra: barraAvance($("avance"), texto, false, DURACION_TIPICA_S.oferta) };
  }
  barraAnadidas.barra.vincular(`horma:avance:anadidas:${[...lote.keys()].sort().join(",")}`);
  const pcts = [...lote.values()].map((e) => (e.fin ? 100 : e.pct));
  barraAnadidas.barra.poner(pcts.reduce((a, b) => a + b, 0) / pcts.length);
}

async function sondearAnadidas() {
  clearTimeout(sondeoAnadidas);
  if (!lote.size) return pintarBarraAnadidas();
  const [p, t] = await Promise.all([api("/api/ofertas/propias"),
                                    api("/api/tareas/activas?tipo=puntuar_propias&tipo=puntuar_una")]);
  await cargarLista();
  if (p.ok) {
    const por = new Map(p.datos.map((x) => [x.id, x]));
    const puntuando = t.ok && t.datos.tareas.length > 0;
    for (const [id, e] of lote) {
      const x = por.get(id);
      const nueva = todas.find((o) => o.id === id);
      if (!x) { lote.delete(id); continue; }
      if (x.estado === "error") { lote.delete(id); avisar(TEXTOS.anadirError, true); continue; }
      e.sinTarea = x.progreso === null || x.progreso === undefined ? e.sinTarea + 1 : 0;
      if (e.sinTarea >= SONDEOS_SIN_TAREA) { lote.delete(id); avisar(textoDeAnadirAplazada(usoActual)); continue; }
      e.pct = x.progreso || 0;
      if (e.pct >= 100 && ((nueva && !nueva.sin_puntuar) || !puntuando)) e.fin = true;
    }
    if ([...lote.values()].every((e) => e.fin)) {
      const ocultas = [...lote.keys()].some((id) => !todas.some((o) => o.id === id));
      lote = new Map();
      await traerPuestosNuevos();
      if (ocultas) avisar(TEXTOS.anadirOculta);
    }
  }
  pintarBarraAnadidas();
  if (lote.size) sondeoAnadidas = setTimeout(sondearAnadidas, SONDEO_MS);
}

// RF-10.6h: el puesto de la oferta añadida ya está en sus preferencias; se suma a las casillas sin tocar
// lo que ella esté cambiando en «Qué buscas».
async function traerPuestosNuevos() {
  const r = await api("/api/preferencias");
  if (!r.ok) return;
  const nuevos = r.datos.puestos.filter((t) => !(guardadas.puestos || []).includes(t));
  guardadas.puestos = r.datos.puestos;
  guardadas.origen = r.datos.origen;
  for (const t of nuevos) {
    if (!puestos.some((p) => p.valor === t)) puestos.push({ valor: t, n: 0, marcado: true });
  }
  if (!nuevos.length) return;
  pintarPuestos();
  avisar(TEXTOS.anadirPuesto(nuevos.join("», «")));
}

// Dos pestañas, un solo botón «Añadir oferta» a la vista: con una dirección o pegando el texto.
function elegirPestanaAnadir(cual) {
  for (const c of ["url", "texto"]) {
    const activa = c === cual;
    $(`formulario-${c}`).hidden = !activa;
    const p = $(`pestana-${c}`);
    p.setAttribute("aria-selected", String(activa));
    p.classList.toggle("activa", activa);
  }
  limpiarRepetida();
  $(cual === "url" ? "url" : "texto").focus();
}
$("pestana-url").addEventListener("click", () => elegirPestanaAnadir("url"));
$("pestana-texto").addEventListener("click", () => elegirPestanaAnadir("texto"));

function abrirAnadir() {
  $("anadir-intro").textContent = TEXTOS.anadirIntro;
  $("anadir-url-ayuda").textContent = TEXTOS.anadirUrl;
  const v = $("ventana-anadir");
  if (!v.open) {
    // Se abre limpia: sin la dirección ni el aviso de la vez anterior (T08r). Con una lectura en marcha se queda la
    // dirección que se está leyendo y su «Leyendo la página…». «Ya añadiste…» lo quita `elegirPestanaAnadir`.
    if (!lecturaBarra) {
      $("url").value = "";
      avisarUrl("");
    }
    v.showModal();
  }
  elegirPestanaAnadir("url");
}
$("abrir-anadir").addEventListener("click", abrirAnadir);
$("anadir-cerrar").addEventListener("click", () => $("ventana-anadir").close());
// «/ofertas#anadir» abre la ventana también si ya estaba en Ofertas (solo cambia el «#», no se recarga).
window.addEventListener("hashchange", () => { if (location.hash === "#anadir") abrirAnadir(); });
// Al cerrarla se quita el «#anadir», para que la misma dirección la vuelva a abrir.
$("ventana-anadir").addEventListener("close", () => {
  $("seguir-extracto").hidden = true;
  sinTextoPendiente = null;
  if (location.hash === "#anadir") history.replaceState(null, "", location.pathname + location.search);
});

$("seguir-extracto").addEventListener("click", async () => {
  const o = sinTextoPendiente;
  if (!o) return;
  const r = await api("/api/candidaturas", { metodo: "POST", cuerpo: { oferta_id: o.id, con_extracto: true, ...(sinCartaPendiente ? { sin_carta: true } : {}) } });
  if (!r.ok) { $("aviso-texto").textContent = r.motivo; return; }
  location.href = `/candidaturas/${r.datos.id}`;
});

$("formulario-texto").addEventListener("submit", async (e) => {
  e.preventDefault();
  const texto = $("texto").value.trim();
  const aviso = $("aviso-texto");
  if (!texto) { aviso.textContent = "Pega el texto de la oferta."; return; }
  $("enviar").disabled = true;
  aviso.className = "suave";
  aviso.textContent = "Enviando…";
  const r = await api("/ofertas", { metodo: "POST", cuerpo: { texto } });
  $("enviar").disabled = false;
  if (!r.ok) {
    aviso.textContent = r.estado === 422 && /^Revisa los datos/.test(r.motivo || "")
      ? "El texto está vacío o es demasiado largo (máximo 20 000 caracteres)." : r.motivo;
    return;
  }
  $("texto").value = "";
  aviso.textContent = "";
  $("ventana-anadir").close();
  avisar("");
  if (r.datos.aplazada) await leerUso();   // sin margen, se analiza cuando vuelva (RF-17.22)
  if (r.datos.aplazada) avisar(textoDeAnadirAplazada(usoActual));
  else if (!r.datos.nueva) avisar(TEXTOS.anadirRepetida);
  else seguirAnadida(r.datos.id);
  await cargarLista();
});

function terminarLectura() {
  sessionStorage.removeItem(CLAVE_LECTURA);
  if (lecturaBarra) lecturaBarra.quitar();   // también borra su clave de avance
  lecturaBarra = null;
  $("enviar-url").disabled = false;
}

// RF-11.29: la dirección ya estaba añadida. Fecha, «Ver oferta» y «Leer de nuevo» (dos botones secundarios en una fila).
function limpiarRepetida() {
  $("repetida-url").replaceChildren();
}

function avisarRepetida(url, oferta) {
  const ver = nodo("button", "Ver oferta", "secundario");
  ver.setAttribute("type", "button");
  ver.addEventListener("click", () => verOriginal(oferta.oferta_id));
  const releer = nodo("button", "Leer de nuevo", "secundario");
  releer.setAttribute("type", "button");
  releer.addEventListener("click", () => leerUrl(url, true));
  const fila = nodo("div", null, "fila");
  fila.append(ver, releer);
  $("repetida-url").replaceChildren(nodo("p", TEXTOS.anadidaYa(fecha(oferta.anadida_en))), fila);
}

// RF-11.30: al leerse bien la página, la misma barra sigue con el análisis (sin quitarla ni bajar). Solo si no hay otras
// añadidas en marcha; devuelve si la ha reutilizado.
function relevarBarra(id, ofertaId) {
  if (!lecturaBarra || ofertaId === null || ofertaId === undefined || lote.size || barraAnadidas) return false;
  const barra = lecturaBarra;
  lecturaBarra = null;
  sessionStorage.removeItem(`horma:avance:lectura:${id}`);
  sessionStorage.removeItem(CLAVE_LECTURA);
  $("enviar-url").disabled = false;
  if (!$("avance").contains(barra.caja)) $("avance").append(barra.caja);
  barraAnadidas = { n: 1, barra };
  return true;
}

async function esperarLectura(id) {
  const r = await api(`/ofertas/url/${id}`);
  if (!r.ok) {
    terminarLectura();
    avisarUrl(r.motivo, true);
    if (!$("ventana-anadir").open) avisar(r.motivo, true);
    return;
  }
  if (r.datos.estado === "pendiente") return setTimeout(() => esperarLectura(id), SONDEO_MS);
  if (!(r.datos.estado === "leida" && relevarBarra(id, r.datos.oferta_id))) terminarLectura();
  if (r.datos.estado === "error") {
    avisarUrl("");
    if (!$("ventana-anadir").open) abrirAnadir();   // lectura retomada: la ventana estaba cerrada
    elegirPestanaAnadir("texto");   // el aviso se pinta en esta pestaña, que es la que ve
    const aviso = $("aviso-texto");
    aviso.className = "alerta";
    aviso.textContent = TEXTOS.anadirUrlFallida;
    return;
  }
  $("url").value = "";
  avisarUrl("");
  $("ventana-anadir").close();
  avisar("");
  seguirAnadida(r.datos.oferta_id);
  await cargarLista();
}

// Lee la dirección y sigue la lectura. Con `releer` («Leer de nuevo», RF-11.29) el servidor actualiza la oferta que ya
// estaba añadida en vez de crear otra.
async function leerUrl(url, releer = false) {
  limpiarRepetida();
  $("enviar-url").disabled = true;
  avisarUrl("Leyendo la página…");
  $("lectura-url").replaceChildren();
  lecturaBarra = barraAvance($("lectura-url"), "Analizando la oferta", false, DURACION_TIPICA_S.oferta);
  lecturaBarra.poner(10);
  const r = await api("/ofertas/url", { metodo: "POST", cuerpo: releer ? { url, releer: true } : { url } });
  if (!r.ok) {
    $("enviar-url").disabled = false;
    $("lectura-url").replaceChildren();
    return avisarUrl(r.motivo, true);
  }
  if (r.datos.repetida) {   // ya estaba añadida: nada que leer, la barra sobra
    lecturaBarra.quitar();
    lecturaBarra = null;
    $("lectura-url").replaceChildren();
    $("enviar-url").disabled = false;
    avisarUrl("");
    return avisarRepetida(url, r.datos);
  }
  sessionStorage.setItem(CLAVE_LECTURA, String(r.datos.id));
  lecturaBarra.vincular(`horma:avance:lectura:${r.datos.id}`);
  await esperarLectura(r.datos.id);
}

$("formulario-url").addEventListener("submit", async (e) => {
  e.preventDefault();
  const url = $("url").value.trim();
  if (!url) return avisarUrl("Pega la dirección de la oferta.", true);
  await leerUrl(url);
});
$("url").addEventListener("input", limpiarRepetida);

// La ventana es modal: para ir a otra pantalla hay que cerrarla. Con la lectura en marcha, la barra sale de la ventana
// y pasa a la página (con su valor y su clave), donde también la pone `retomarLectura` (M16).
$("ventana-anadir").addEventListener("close", () => {
  if (lecturaBarra && $("lectura-url").contains(lecturaBarra.caja)) $("avance").append(lecturaBarra.caja);
});

// Al volver a Ofertas con una lectura por URL en curso: barra en la página (la ventana no se reabre) y se sigue la lectura.
async function retomarLectura() {
  const id = sessionStorage.getItem(CLAVE_LECTURA);
  if (!id) return;
  lecturaBarra = barraAvance($("avance"), "Analizando la oferta", false, DURACION_TIPICA_S.oferta);
  lecturaBarra.vincular(`horma:avance:lectura:${id}`);
  lecturaBarra.poner(10);
  $("enviar-url").disabled = true;
  avisarUrl("Leyendo la página…");
  await esperarLectura(id);
}

// La pregunta de la copia de filtros del envío (RF-11.3). El interruptor está en «Envío automático» (RF-21.23).
async function pintarEnvio() {
  const r = await api("/api/envio");
  if (!r.ok) return;
  const caja = $("envio-cambiado");
  $("envio").hidden = caja.hidden = !(r.datos.activo && r.datos.filtros_cambiados);
  if (caja.hidden) return;
  const si = nodo("button", TEXTOS.envio.aplicar, "secundario");
  const no = nodo("button", TEXTOS.envio.noAplicar, "secundario");
  si.type = no.type = "button";
  si.addEventListener("click", async () => {
    const p = await api("/api/envio/filtros", { metodo: "POST" });
    if (!p.ok) return avisar(p.motivo, true);
    caja.hidden = true;
  });
  no.addEventListener("click", () => { caja.hidden = true; });
  caja.replaceChildren(nodo("span", TEXTOS.envio.cambiado), si, no);
}

(async () => {
  if (!(await arrancar("/ofertas"))) return;
  pintarEnvio();
  vista = leerVista();
  // El enlace del correo de ofertas (RF-15.32): esa oferta, abierta y a la vista aunque se salga del rango.
  const pedida = Number(location.hash.match(/^#oferta=(\d+)$/)?.[1]);
  if (pedida) {
    corregidas.add(pedida);
    abiertas = new Set([pedida]);
  }
  if (location.hash === "#anadir") abrirAnadir();
  // Todo lo que no depende entre sí, a la vez, y cada dato una sola vez (RF-10.22).
  const [p, o, lista] = await Promise.all([api("/api/preferencias"), api("/api/preferencias/opciones"),
                                           api("/api/recomendaciones"), leerUso(), pedirPerfil()]);
  if (!p.ok || !o.ok) return avisar(p.motivo || o.motivo, true);
  guardadas = p.datos;
  opciones = o.datos;
  pintarQueBuscas();
  // Sin esperar, antes de la lista: la barra sale enseguida con su valor guardado. Va tras las preferencias
  // porque, si la oferta ya está lista, su seguimiento usa `guardadas` (traerPuestosNuevos).
  retomarLectura();
  pintarAvisosDeUso();
  await cargarLista(lista);
  if (pedida) $(`oferta-${pedida}`)?.scrollIntoView();
  pintarTitular();
  await retomarOLanzar();
  // Al volver a la pantalla se retoma el seguimiento de las añadidas que aún se analizan o esperan nota.
  const [propias, activas] = await Promise.all([api("/api/ofertas/propias"),
                                                api("/api/tareas/activas?tipo=puntuar_propias&tipo=puntuar_una")]);
  if (propias.ok) {
    for (const id of anadidasPorRetomar(propias.datos, todas, activas.ok && activas.datos.tareas.length > 0)) seguirAnadida(id);
  }
})();
