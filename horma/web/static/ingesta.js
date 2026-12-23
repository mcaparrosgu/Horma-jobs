// Dashboard de ingesta. Todo el texto que viene de la API se pinta con textContent: nunca como HTML.
let conservados = {};
let editando = null; // id de la fuente que se edita, o null si es nueva
let temporizador = null;
const pendientes = new Set(); // calificaciones que aún no han terminado

function boton(texto, accion, clase) {
  const b = nodo("button", texto, clase);
  b.type = "button";
  b.addEventListener("click", accion);
  return b;
}

// Las utilidades ($, nodo, avisar, api, csrf) son las de comun.js; aquí solo se adapta `api` a «lanza si falla».
async function llamar(metodo, ruta, cuerpo) {
  const r = await api(ruta, { metodo, cuerpo });
  if (!r.ok) throw new Error(r.motivo);
  return r.datos;
}

const fechaHora = (v) => (v ? new Date(v).toLocaleString("es-ES") : "—");

function textoEjecucion(c) {
  if (!c) return "Sin ejecuciones todavía.";
  const base = `Última ejecución: ${c.estado} · ${fechaHora(c.terminada_en || c.creada_en)}`;
  if (c.estado === "hecha" || c.estado === "error") {
    return `${base} · recibidas ${c.recibidas} · nuevas ${c.nuevas} · repetidas ${c.repetidas} · errores ${c.errores}`;
  }
  return base;
}

function veredicto(c) {
  if (c.pendiente_revisar) return "PENDIENTE DE REVISAR";
  if (c.apta) return c.prohibe_copiar ? "APTA SIN COPIAR" : "APTA";
  return c.limita_uso && c.robots_permite && c.permite_uso_automatizado !== false ? "A PERMISO" : "NO APTA";
}

// Estado de la fuente (RF-14.35): activa, pausada, no apta, con aviso o inactiva.
function estadoFuente(f) {
  if (f.estado === "pausada") return ["pausada", "estado error"];
  if (f.estado !== "no_apta" && !f.apta && f.calificacion && f.calificacion.pendiente_revisar) {
    return ["pendiente de revisar", "estado error"];
  }
  if (f.estado !== "no_apta" && f.a_permiso) return ["a permiso", "estado error"];
  if (f.estado === "no_apta" || (f.calificacion && !f.apta)) return ["no apta", "estado error"];
  if (f.estado === "aviso") return ["con aviso", "estado error"];
  return f.activa ? ["activa", "estado"] : ["inactiva", "estado apagado"];
}

const PASOS_EMBUDO = [["descubiertas", "descubiertas"], ["espana", "de España"], ["nuevas", "nuevas"],
  ["cambiadas", "cambiadas"], ["sin_cambios", "sin cambios"], ["con_texto", "con texto"], ["sin_lugar", "sin lugar"],
  ["repetidas", "repetidas"], ["retiradas", "retiradas"], ["tablones", "tablones leídos"],
  ["tablones_saltados", "tablones saltados"]];

function textoEmbudo(e) {
  if (!e) return "";
  const pasos = PASOS_EMBUDO.filter(([c]) => typeof e[c] === "number").map(([c, t]) => `${e[c]} ${t}`);
  const fuera = Object.values(e.descartadas || {}).reduce((a, b) => a + b, 0);
  if (fuera) pasos.push(`${fuera} descartadas`);
  return pasos.length ? `Embudo: ${pasos.join(" · ")}` : "";
}

// RF-14.43: de sus ofertas vigentes, cuántas dicen cada dato y de dónde sale.
function textoDatos(d) {
  const pct = (n) => `${Math.round((100 * n) / d.total)} %`;
  const partes = [["contrato", "Contrato"], ["jornada", "Jornada"], ["modalidad", "Modalidad"]].map(([clave, nombre]) =>
    `${nombre} ${pct(d[clave].con)} (fuente ${pct(d[clave].de_fuente)}, texto ${pct(d[clave].con - d[clave].de_fuente)})`);
  return `Datos en ${d.total} vigentes: ${partes.join(" · ")}`;
}

function tarjetaFuente(f) {
  const li = nodo("li", null, "tarjeta");
  li.append(nodo("span", ...estadoFuente(f)));
  li.append(nodo("h3", f.nombre));
  li.append(nodo("p", f.web, "suave"));
  li.append(nodo("p", `Vía: ${f.via}`, "suave"));
  if (f.motivo_estado) li.append(nodo("p", f.motivo_estado, "alerta"));
  const c = f.calificacion;
  if (c) {
    if (c.permiso_fecha) {
      const cubre = c.permiso_cubre_pago ? "cubre usuarias y pago" : "no cubre usuarias ni pago";
      li.append(nodo("p", `«Sí» de ${c.permiso_quien}, ${new Date(c.permiso_fecha).toLocaleDateString("es-ES")}: ${cubre}.`));
    }
    li.append(nodo("p", `Calificación: ${veredicto(c)} (${fechaHora(c.calificada_en)})`, c.apta ? null : "alerta"));
    for (const m of c.motivos || []) li.append(nodo("p", `· ${m}`, "suave"));
  } else if (!f.apta) {
    li.append(nodo("p", "Sin calificar: no se puede activar.", "suave"));
  }
  if (f.a_permiso) li.append(nodo("p", "Necesita un «sí» escrito o su feed.", "alerta"));
  if (f.sin_copiar) li.append(nodo("p", "Sin copiar: solo datos, análisis y enlace.", "suave"));
  if (f.solo_extracto) li.append(nodo("p", "Solo extracto y enlace al original.", "suave"));
  li.append(nodo("p", f.cada_horas ? `Intervalo: cada ${f.cada_horas} h` : "Intervalo: cada 24 h (por defecto)", "suave"));
  if (f.datos_oferta) li.append(nodo("p", textoDatos(f.datos_oferta), "suave"));
  const completa = f.ultima_completa;
  li.append(nodo("p", completa ? `Última pasada completa: ${fechaHora(completa.terminada_en)}` : "Sin ninguna pasada completa.", "suave"));
  const ejecucion = f.ultima_ejecucion;
  li.append(nodo("p", textoEjecucion(ejecucion), ejecucion && ejecucion.estado === "error" ? "alerta" : null));
  if (ejecucion && ejecucion.motivo_error) li.append(nodo("p", ejecucion.motivo_error, "alerta"));
  const embudo = textoEmbudo(ejecucion && ejecucion.embudo);
  if (embudo) li.append(nodo("p", embudo, "suave"));

  const acciones = nodo("div", null, "fila acciones-fuente");
  const limite = nodo("input");
  limite.type = "number";
  limite.min = "1";
  limite.max = "500";
  limite.value = "20";
  limite.className = "corto";
  limite.setAttribute("aria-label", `Límite de ofertas para ${f.nombre}`);
  const lanzar = boton("Lanzar ingesta", async () => {
    try {
      await llamar("POST", "/api/ingesta/ejecuciones", { fuente_id: f.id, limite: Number(limite.value) || 20 });
      avisar(`Ejecución pedida para ${f.nombre}. La ejecuta el ingestor.`);
      await cargar();
    } catch (e) {
      avisar(e.message, true);
    }
  });
  lanzar.disabled = !f.activa;
  acciones.append(limite, lanzar);
  const activar = boton(f.activa ? "Desactivar" : "Activar", () => cambiarActiva(f), "secundario");
  if (!f.activa && !f.apta) {
    activar.disabled = true;
    activar.title = f.a_permiso ? "Necesita un «sí» escrito o su feed" : "Solo se activa una fuente con calificación apta";
  }
  acciones.append(activar);
  if (f.a_permiso) acciones.append(boton("Anotar permiso", () => abrirPermiso(f), "secundario"));
  acciones.append(boton("Editar", () => abrirEditor(f), "secundario"));
  acciones.append(boton("Calificar", () => calificar(f.web), "secundario"));
  li.append(acciones);
  return li;
}

// «Anotar permiso» (RF-14.16c): la calificación manual de siempre, con fecha, quién y qué cubre.
let conPermiso = null;
function abrirPermiso(f) {
  conPermiso = f;
  $("form-permiso").reset();
  $("t-permiso").textContent = `Anotar permiso: ${f.nombre}`;
  $("permiso").hidden = false;
  $("form-permiso").elements.fecha.focus();
}
$("cancelar-permiso").addEventListener("click", () => {
  $("permiso").hidden = true;
});
$("form-permiso").addEventListener("submit", async (e) => {
  e.preventDefault();
  const c = e.target.elements;
  try {
    await llamar("POST", "/api/fuentes/calificaciones/manual", {
      url: conPermiso.web,
      motivo: c.motivo.value.trim(),
      permiso: { fecha: c.fecha.value, quien: c.quien.value.trim(), cubre_pago: c.cubre.value === "si" },
    });
    $("permiso").hidden = true;
    avisar(`Permiso anotado. Ya puedes activar ${conPermiso.nombre}.`);
    await cargar();
  } catch (err) {
    avisar(err.message, true);
  }
});

async function cambiarActiva(f) {
  const { id, calificacion, ultima_ejecucion, ultima_completa, apta, solo_extracto, sin_copiar, a_permiso, ...datos } = f;
  try {
    await llamar("PUT", `/api/fuentes/${id}`, { ...datos, activa: !f.activa });
    avisar(`${f.nombre}: ${f.activa ? "desactivada" : "activada"}.`);
    await cargar();
  } catch (e) {
    avisar(e.message, true);
  }
}

function abrirEditor(f) {
  const form = $("form-fuente");
  editando = f ? f.id : null;
  // Campos de la fase 5 que el formulario no edita (se editan en config/endpoints.json): se conservan.
  conservados = f ? {
    auth_basica: f.auth_basica, detalle: f.detalle, atribucion: f.atribucion, conector: f.conector,
    via: f.via, pausa_s: f.pausa_s, licencia_abierta: f.licencia_abierta,
    hosts: f.hosts, extracto: f.extracto, empleo_publico: f.empleo_publico,
  } : {};
  form.nombre.value = f ? f.nombre : "";
  form.metodo.value = f ? f.metodo : "GET";
  form.web.value = f ? f.web : "";
  form.url.value = f ? f.url : "";
  form.variable_clave.value = f && f.variable_clave ? f.variable_clave : "";
  form.activa.checked = f ? f.activa : false;
  form.cada_horas.value = f && f.cada_horas ? f.cada_horas : "";
  form.parametros.value = JSON.stringify(f ? f.parametros : {}, null, 2);
  form.cabeceras.value = JSON.stringify(f ? f.cabeceras : {}, null, 2);
  form.mapeo.value = JSON.stringify(f ? f.mapeo : { lista: "", id: "", titulo: "", descripcion: "" }, null, 2);
  $("editor").hidden = false;
  form.nombre.focus();
}

$("nueva-fuente").addEventListener("click", () => abrirEditor(null));
$("cancelar").addEventListener("click", () => {
  $("editor").hidden = true;
});

$("form-fuente").addEventListener("submit", async (e) => {
  e.preventDefault();
  const form = e.target;
  let cuerpo;
  try {
    cuerpo = {
      nombre: form.nombre.value.trim(),
      web: form.web.value.trim(),
      url: form.url.value.trim(),
      metodo: form.metodo.value,
      variable_clave: form.variable_clave.value.trim() || null,
      activa: form.activa.checked,
      cada_horas: Number(form.cada_horas.value) || null,
      parametros: JSON.parse(form.parametros.value || "{}"),
      cabeceras: JSON.parse(form.cabeceras.value || "{}"),
      mapeo: JSON.parse(form.mapeo.value || "{}"),
      ...conservados,
    };
  } catch {
    avisar("Parámetros, cabeceras y mapeo tienen que ser JSON válido.", true);
    return;
  }
  try {
    if (editando) await llamar("PUT", `/api/fuentes/${editando}`, cuerpo);
    else await llamar("POST", "/api/fuentes", cuerpo);
    $("editor").hidden = true;
    avisar("Fuente guardada.");
    await cargar();
  } catch (err) {
    avisar(err.message, true);
  }
});

async function calificar(url, condiciones) {
  try {
    const r = await llamar("POST", "/api/fuentes/calificaciones", { url, condiciones_url: condiciones || null });
    pendientes.add(r.id);
    avisar(`Calificación de ${url} pedida; la hace el worker.`);
    await cargarCalificaciones();
    await cargar(); // arma el temporizador que refresca hasta que termine
  } catch (e) {
    avisar(e.message, true);
  }
}

$("form-calificar").addEventListener("submit", async (e) => {
  e.preventDefault();
  await calificar(e.target.url.value.trim(), e.target.condiciones_url.value.trim());
  e.target.reset();
});

async function cargarCalificaciones() {
  const lista = $("calificaciones");
  const items = [];
  for (const id of [...pendientes]) {
    try {
      const c = await llamar("GET", `/api/fuentes/calificaciones/${id}`);
      if (c.estado !== "pendiente") pendientes.delete(id);
      const li = nodo("li", null, "tarjeta");
      const titulo = c.estado === "pendiente" ? "calificando…" : c.estado === "error" ? "error" : veredicto(c);
      li.append(nodo("span", titulo, c.apta ? "estado" : "estado error"));
      li.append(nodo("h3", c.url));
      if (c.condiciones_url) li.append(nodo("p", `Condiciones: ${c.condiciones_url}`, "suave"));
      for (const m of c.motivos || []) li.append(nodo("p", `· ${m}`, "suave"));
      if (c.motivo_error) li.append(nodo("p", c.motivo_error, "alerta"));
      if (c.instrucciones_embebidas && c.instrucciones_embebidas.length) {
        li.append(nodo("p", `Instrucciones detectadas y no ejecutadas: ${c.instrucciones_embebidas.length}`, "alerta"));
      }
      items.push(li);
    } catch {
      pendientes.delete(id);
    }
  }
  if (items.length) lista.replaceChildren(...items);
}

async function cargarClaves() {
  const claves = await llamar("GET", "/api/claves");
  $("claves").replaceChildren(
    ...claves.map((k) => {
      const li = nodo("li", null, "tarjeta");
      li.append(nodo("span", k.revocada_en ? "revocada" : k.alcance, k.revocada_en ? "estado apagado" : "estado"));
      li.append(nodo("h3", k.nombre));
      li.append(nodo("p", `${k.prefijo}… · creada ${fechaHora(k.creada_en)}`, "suave"));
      if (!k.revocada_en) {
        li.append(
          boton("Revocar", async () => {
            try {
              await llamar("DELETE", `/api/claves/${k.id}`);
              avisar("Clave revocada.");
              await cargarClaves();
            } catch (e) {
              avisar(e.message, true);
            }
          }, "secundario"),
        );
      }
      return li;
    }),
  );
}

$("form-clave").addEventListener("submit", async (e) => {
  e.preventDefault();
  try {
    const r = await llamar("POST", "/api/claves", { nombre: e.target.nombre.value.trim(), alcance: e.target.alcance.value });
    const aviso = $("clave-nueva");
    aviso.textContent = `Copia la clave ahora; no se volverá a enseñar: ${r.clave}`;
    aviso.hidden = false;
    e.target.reset();
    await cargarClaves();
  } catch (err) {
    avisar(err.message, true);
  }
});

// Buscador y filtro (RF-7.6): se filtra en el navegador sobre la lista ya cargada, sin tildes ni mayúsculas.
let fuentesCargadas = [];
const sinTildes = (t) => String(t || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
const FILTROS_FUENTE = {
  todas: () => true,
  activas: (f) => f.activa,
  inactivas: (f) => !f.activa,
  "no-aptas": (f) => Boolean(f.calificacion) && !f.apta,
  "sin-calificar": (f) => !f.calificacion,
};
function pintarFuentes() {
  const q = sinTildes($("buscar-fuente").value.trim());
  const pasa = FILTROS_FUENTE[$("filtro-fuente").value] || FILTROS_FUENTE.todas;
  const vistas = fuentesCargadas.filter((f) => pasa(f) && sinTildes(f.nombre).includes(q));
  $("fuentes").replaceChildren(...vistas.map(tarjetaFuente));
  $("sin-fuentes").hidden = vistas.length > 0;
}
$("buscar-fuente").addEventListener("input", pintarFuentes);
$("filtro-fuente").addEventListener("change", pintarFuentes);

// No pisa lo que se está escribiendo: la lista se refresca sola mientras hay ejecuciones en marcha.
function pintarAjustes(ajustes) {
  for (const a of ajustes) {
    const campo = $("form-ajustes").elements[a.clave];
    if (!campo.dataset.tocado) campo.value = a.valor;
    const fabrica = campo.options ? campo.options[a.fabrica].text : a.fabrica.toLocaleString("es-ES");
    campo.nextElementSibling.textContent = `De fábrica: ${fabrica}`;
  }
}
$("form-ajustes").addEventListener("input", (e) => { e.target.dataset.tocado = "1"; });
$("form-ajustes").addEventListener("submit", async (e) => {
  e.preventDefault();
  try {
    for (const campo of e.target.querySelectorAll("input, select")) {
      if (!campo.dataset.tocado) continue;
      await llamar("PUT", `/api/ingesta/ajustes/${campo.name}`, { valor: Number(campo.value) });
      delete campo.dataset.tocado;
    }
    avisar("Ajustes guardados.");
    await cargar();
  } catch (err) {
    avisar(err.message, true);
  }
});

$("form-exclusion").addEventListener("submit", async (e) => {
  e.preventDefault();
  const form = e.target;
  try {
    const r = await llamar("POST", "/api/ingesta/exclusiones", { dominio: form.dominio.value.trim(), motivo: form.motivo.value.trim() });
    avisar(`${r.dominio} excluido: ${r.borradas} ofertas borradas.`);
    form.reset();
    await cargar();
  } catch (err) {
    avisar(err.message, true);
  }
});

function pintarExclusiones(dominios) {
  const filas = dominios.map((d) => {
    const li = nodo("li");
    li.append(nodo("span", d), boton("Volver a incluir", async () => {
      try {
        await llamar("DELETE", `/api/ingesta/exclusiones/${encodeURIComponent(d)}`);
        avisar(`${d} incluido otra vez. Sus ofertas vuelven en la próxima pasada.`);
        await cargar();
      } catch (e) {
        avisar(e.message, true);
      }
    }, "secundario"));
    return li;
  });
  $("exclusiones").replaceChildren(...(filas.length ? filas : [nodo("li", "Ninguno.", "suave")]));
}

// Informe diario del vigía (RF-14.30): lo que pide mirar, en frases; no activa nada.
function lineasVigia(c) {
  const f = c.fuentes || {};
  const nombres = (lista) => lista.map((x) => x.fuente || x.host).join(", ");
  const lineas = [];
  const sin = (f.sin_pasada_fuentes || []).map((x) => `${x.fuente} (${Math.round(x.horas)} h)`);
  if (sin.length) lineas.push(`Sin pasada completa en más de un día: ${sin.join(", ")}.`);
  if ((f.sin_pasada || {}).aviso) lineas.push(`Ninguna fuente ha cerrado una pasada completa en ${Math.round(f.sin_pasada.horas)} h.`);
  if ((f.avisos || []).length) lineas.push(`Fuentes en aviso: ${nombres(f.avisos)}.`);
  if ((f.pausadas || []).length) lineas.push(`Fuentes en pausa: ${nombres(f.pausadas)}.`);
  if ((f.bloqueos_403 || []).length) lineas.push(`Con bloqueo 403: ${nombres(f.bloqueos_403)}.`);
  const bajos = (f.campos_bajos || []).map((x) => `${x.fuente}: ${x.campo} ${x.pct} %${x.nuevo ? " (nuevo)" : ""}`);
  if (bajos.length) lineas.push(`Campos por debajo del 90 %: ${bajos.join("; ")}.`);
  const r = c.robots || {};
  if ((r.cambios || []).length) lineas.push(`Cambió el robots.txt de: ${nombres(r.cambios)}.`);
  if ((r.paradas || []).length) lineas.push(`Paradas por su robots.txt: ${r.paradas.join(", ")}.`);
  if (((c.condiciones || {}).cambios || []).length) lineas.push(`Cambiaron las condiciones de: ${nombres(c.condiciones.cambios)}.`);
  for (const a of c.apify || []) {
    if (a.difiere) lineas.push(`Apify, ${a.fuente}: el precio por oferta ya no es el configurado.`);
  }
  if (c.candidatas) {
    const k = c.candidatas;
    lineas.push(`Candidatas: ${k.nuevas} nuevas, ${k.calificadas} calificadas hoy, ${k.pendientes} pendientes${k.tope_alcanzado ? " (tope del día alcanzado)" : ""}.`);
  }
  return lineas.length ? lineas : ["Sin novedades."];
}

function pintarVigia(v) {
  $("vigia-fecha").textContent = v ? `Informe del ${new Date(`${v.fecha}T12:00:00`).toLocaleDateString("es-ES")}.` : "";
  $("vigia").replaceChildren(...(v ? lineasVigia(v.contenido) : ["Todavía no hay informe."]).map((t) => nodo("li", t)));
}

async function cargar() {
  const r = await llamar("GET", "/api/ingesta/resumen");
  const estados = Object.entries(r.ofertas_por_estado);
  $("estados").replaceChildren(
    ...(estados.length ? estados.map(([e, n]) => nodo("li", `${e}: ${n}`, "chip")) : [nodo("li", "Sin ofertas todavía.", "chip")]),
  );
  fuentesCargadas = r.fuentes;
  pintarFuentes();
  $("gasto-hoy").textContent = `Gasto de la ingesta hoy: ${r.gasto_hoy_usd.toFixed(2)} USD`;
  pintarVigia(r.vigia);
  pintarAjustes(r.ajustes);
  pintarExclusiones(r.exclusiones);
  const errores = [
    ...r.errores.map((o) => [`Oferta ${o.id}${o.fuente ? ` (${o.fuente})` : ""}: ${o.titulo || "sin título"}`, o.motivo_error]),
    ...r.ejecuciones_con_error.map((c) => [`Ejecución ${c.id} de ${c.fuente}`, c.motivo_error]),
  ];
  $("errores").replaceChildren(
    ...errores.map(([titulo, motivo]) => {
      const li = nodo("li", null, "tarjeta");
      li.append(nodo("h3", titulo), nodo("p", motivo, "alerta"));
      return li;
    }),
  );
  $("sin-errores").hidden = errores.length > 0;
  clearTimeout(temporizador);
  const enMarcha = r.fuentes.some((f) => f.ultima_ejecucion && ["pendiente", "en_curso"].includes(f.ultima_ejecucion.estado));
  if (enMarcha || pendientes.size) {
    temporizador = setTimeout(async () => {
      await cargarCalificaciones();
      await cargar();
    }, 4000);
  }
}

async function iniciar() {
  if (!(await arrancarAdmin())) return;
  try {
    await cargar();
    await cargarClaves();
  } catch (e) {
    avisar(e.message, true);
  }
}

iniciar();
