// Pantalla de costes. Todo lo que viene de la API se pinta con textContent: nunca como HTML.
const usd = (n) => `${Number(n).toFixed(4)} USD`;
const porcentaje = (n) => `${(Number(n) * 100).toFixed(1)} %`;
const entero = (n) => Number(n).toLocaleString("es-ES");

// Fila «Total» (RF-7.8): sumas, y latencia y errores medios ponderados por las llamadas.
function totales(filas) {
  const suma = (k) => filas.reduce((a, f) => a + Number(f[k]), 0);
  const llamadas = suma("llamadas");
  const ponderada = (k) => (llamadas ? filas.reduce((a, f) => a + Number(f[k]) * Number(f.llamadas), 0) / llamadas : 0);
  return { llamadas, coste: suma("coste"), tokens_entrada: suma("tokens_entrada"),
           tokens_salida: suma("tokens_salida"), latencia_media_ms: Math.round(ponderada("latencia_media_ms")),
           tasa_errores: ponderada("tasa_errores") };
}

function tabla(id, columnas, filas) {
  const t = $(id);
  t.replaceChildren();
  const cabecera = nodo("tr");
  columnas.forEach((c) => cabecera.append(nodo("th", c.titulo)));
  const encabezado = nodo("thead");
  encabezado.append(cabecera);
  t.append(encabezado);
  const cuerpo = nodo("tbody");
  filas.forEach((f) => {
    const tr = nodo("tr");
    columnas.forEach((c) => tr.append(nodo("td", c.formato ? c.formato(f[c.clave]) : f[c.clave])));
    cuerpo.append(tr);
  });
  if (!filas.length) {
    const tr = nodo("tr");
    const td = nodo("td", "Sin llamadas en este periodo.");
    td.colSpan = columnas.length;
    tr.append(td);
    cuerpo.append(tr);
  }
  t.append(cuerpo);
  if (filas.length) {
    const total = totales(filas);
    const tr = nodo("tr");
    columnas.forEach((c, i) => tr.append(nodo(i === 0 ? "th" : "td", i === 0 ? "Total" : c.formato(total[c.clave]))));
    const pie = nodo("tfoot");
    pie.append(tr);
    t.append(pie);
  }
}

const CIFRAS = [
  { titulo: "Llamadas", clave: "llamadas", formato: entero },
  { titulo: "Coste", clave: "coste", formato: usd },
  { titulo: "Tokens ent.", clave: "tokens_entrada", formato: entero },
  { titulo: "Tokens sal.", clave: "tokens_salida", formato: entero },
  { titulo: "Latencia media", clave: "latencia_media_ms", formato: (n) => `${entero(n)} ms` },
  { titulo: "Errores", clave: "tasa_errores", formato: porcentaje },
];

function pintar(r) {
  tabla("dias", [{ titulo: "Día", clave: "dia" }, ...CIFRAS], r.dias);
  tabla("agentes", [{ titulo: "Agente", clave: "agente" }, ...CIFRAS], r.agentes);
  tabla("modelos", [{ titulo: "Modelo", clave: "modelo" }, ...CIFRAS], r.modelos);

  const alertas = $("alertas");
  alertas.replaceChildren();
  r.alertas.forEach((a) => {
    const fecha = new Date(a.creada_en).toLocaleString("es-ES");
    // El servidor manda el nombre y las cifras ya redactados para cada tipo (envío y cobro, incluidos).
    const li = nodo("li", `${a.nombre}: ${a.cifras} · ${fecha}` +
      (a.correo_enviado ? " · correo enviado" : " · sin correo"), "tarjeta alerta");
    alertas.append(li);
  });
  $("sin-alertas").hidden = r.alertas.length > 0;

  const tareas = $("tareas");
  tareas.replaceChildren();
  r.tareas_en_error.forEach((t) => tareas.append(nodo("li", `${t.tipo}: ${t.n}`, "chip")));
  $("sin-tareas").hidden = r.tareas_en_error.length > 0;
}

// --- topes por usuaria (spec 017, RF-17.2 y 17.25) ----------------------------------------------------------------
const CAMPOS_PLAN = [["candidaturas_periodo", "Candidaturas del periodo", 1], ["tope_periodo_usd", "Tope del periodo (USD)", 0.01],
  ["tope_dia_usd", "Tope del día (USD)", 0.01], ["tope_dia_paquete_usd", "Tope del día con paquete (USD)", 0.01],
  ["puntuar_dia_usd", "Puntuar sola al día (USD)", 0.01]];
const CAMPOS_AJUSTES = [["pase_dias", "Días del pase", 1], ["paquete_candidaturas", "Candidaturas del paquete", 1],
  ["paquete_usd", "Sube el tope cada paquete (USD)", 0.01], ["gratuito_puntuar", "Ofertas que puntúa el gratuito", 1]];

// En euros en pantalla y en céntimos en la API (spec 019, RF-19.2).
const CAMPOS_PRECIOS = [["precio_pase_cent", "Pase (€, IVA incluido)", 0.01, 100],
  ["precio_paquete_cent", "Paquete (€, IVA incluido)", 0.01, 100]];

async function pintarPrecios() {
  const r = await api("/api/costes/precios");
  if (!r.ok) return avisar(r.motivo, true);
  $("precios").replaceChildren(formularioDeTopes("Pase y paquete", "/api/costes/precios", CAMPOS_PRECIOS,
    r.datos.valores, r.datos.fabrica));
}

// Un formulario por plan y otro para los ajustes: guardar y volver al de fábrica.
function formularioDeTopes(titulo, ruta, campos, valores, fabrica) {
  const f = nodo("form", null, "panel");
  f.append(nodo("h3", titulo, "subtitulo"));
  const rejilla = nodo("div", null, "rejilla rejilla-topes");
  const entradas = campos.map(([clave, texto, paso, factor = 1]) => {
    const i = nodo("input");
    i.type = "number";
    i.min = "0";
    i.step = String(paso);
    i.required = true;
    i.name = clave;
    i.value = String(valores[clave] / factor);
    i.dataset.factor = factor;
    const etiqueta = campo(`${texto} · fábrica: ${String(fabrica[clave] / factor).replace(".", ",")}`, i);
    rejilla.append(etiqueta);
    return i;
  });
  const botones = nodo("div", null, "acciones-datos");
  const guardar = nodo("button", "Guardar", "primario-mov");
  guardar.type = "submit";
  const volver = nodo("button", "Volver al de fábrica", "secundario");
  volver.type = "button";
  botones.append(guardar, volver);
  f.append(rejilla, botones);
  const hecho = async (r, mensaje) => {
    if (!r.ok) return avisar(r.motivo, true);
    await refrescar();
    avisar(mensaje);
  };
  f.addEventListener("submit", async (e) => {
    e.preventDefault();
    const cuerpo = Object.fromEntries(entradas.map((i) => {
      const n = Number(i.value) * i.dataset.factor;
      return [i.name, i.dataset.factor === "1" ? n : Math.round(n)];
    }));
    await hecho(await api(ruta, { metodo: "PUT", cuerpo }), `Guardado: ${titulo}.`);
  });
  volver.addEventListener("click", async () => {
    await hecho(await api(`${ruta}/fabrica`, { metodo: "POST" }), `${titulo}: valores de fábrica.`);
  });
  return f;
}

function pintarTopes(t) {
  $("avisos-topes").replaceChildren(...t.avisos.map((a) => nodo("li", a, "tarjeta alerta")));
  $("topes").replaceChildren(
    ...t.planes.map((p) => formularioDeTopes(p.nombre, `/api/costes/planes/${p.clave}`, CAMPOS_PLAN, p.valores, p.fabrica)),
    formularioDeTopes("Pase, paquete y gratuito", "/api/costes/ajustes", CAMPOS_AJUSTES, t.ajustes, t.ajustes_fabrica));
}

// --- códigos de pase (RF-17.24b): con sus usos, nunca quién lo canjeó -----------------------------------------------
async function pintarCodigos() {
  const r = await api("/api/costes/codigos");
  if (!r.ok) return avisar(r.motivo, true);
  filasDeTabla("codigos", ["Código", "Usos", "Caduca", "Estado", ""], r.datos.codigos.map((c) => {
    let accion = "";
    if (c.activo) {
      accion = nodo("button", "Desactivar", "secundario");
      accion.type = "button";
      accion.addEventListener("click", async () => {
        const d = await api(`/api/costes/codigos/${c.codigo}/desactivar`, { metodo: "POST" });
        if (!d.ok) return avisar(d.motivo, true);
        await pintarCodigos();
      });
    }
    return [c.codigo, `${c.usos} de ${c.usos_max}`, c.caduca_en ? fecha(c.caduca_en) : "No caduca",
      c.activo ? "Activo" : "Desactivado", accion];
  }), "Aún no hay códigos.");
}

function filasDeTabla(id, titulos, filas, vacio) {
  const cabecera = nodo("tr");
  cabecera.append(...titulos.map((t) => nodo("th", t)));
  const encabezado = nodo("thead");
  encabezado.append(cabecera);
  const cuerpo = nodo("tbody");
  cuerpo.append(...filas.map((celdas) => {
    const tr = nodo("tr");
    tr.append(...celdas.map((c) => {
      const td = nodo("td");
      td.append(c);
      return td;
    }));
    return tr;
  }));
  if (!filas.length) {
    const tr = nodo("tr");
    const td = nodo("td", vacio);
    td.colSpan = titulos.length;
    tr.append(td);
    cuerpo.append(tr);
  }
  $(id).replaceChildren(encabezado, cuerpo);
}

$("nuevo-codigo").addEventListener("submit", async (e) => {
  e.preventDefault();
  const cuerpo = { usos_max: Number($("codigo-usos").value), caduca_en: $("codigo-caduca").value || null };
  const r = await api("/api/costes/codigos", { metodo: "POST", cuerpo });
  if (!r.ok) return avisar(r.motivo, true);
  await pintarCodigos();
  avisar(`Código creado: ${r.datos.codigo}`);
});

// --- uso por usuaria (RF-17.24): solo agregados ---------------------------------------------------------------------
function pintarUsoAgregado(u) {
  const reparto = (r) => (r ? `media ${usd(r.media)} · p90 ${usd(r.p90)} · máximo ${usd(r.maximo)}` : "Sin datos");
  const decimal = (n) => Number(n).toLocaleString("es-ES", { maximumFractionDigits: 1 });
  const filas = [
    ["Usuarios activos este mes", `${u.activas_mes} (${u.con_pase} con pase, ${u.en_gratuito} en el gratuito)`],
    ["Gasto hoy, con pase", reparto(u.gasto_hoy.pase)], ["Gasto hoy, gratuito", reparto(u.gasto_hoy.gratuito)],
    ["Gasto del periodo, con pase", reparto(u.gasto_periodo.pase)], ["Gasto del periodo, gratuito", reparto(u.gasto_periodo.gratuito)],
    ["Gasto del primer día de las nuevas del mes (media)", usd(u.primer_dia_nuevas)],
    ["Candidaturas por usuario en el periodo", `media ${decimal(u.candidaturas.media)} · máximo ${u.candidaturas.maximo}`],
    ["Candidaturas de paquete gastadas este mes", entero(u.de_paquete_mes)],
    ["Pases activados este mes", `${u.pases_mes.codigo} por código, ${u.pases_mes.compra} comprados`],
    ["Usuarios con saldo de paquete", entero(u.con_paquete)],
    ["Usuarios que hoy han llegado a su tope del día", entero(u.en_tope_dia)],
    ["Días del mes con algún usuario en su tope", entero(u.dias_con_tope)],
    ["Usuarios en su tope del periodo", entero(u.en_tope_periodo)],
    ["Ofertas puntuadas por usuario y día (media)", decimal(u.puntuadas_por_dia)],
    ["Perfiles rehechos este mes", entero(u.perfiles_mes)],
    ["Coste medio de una candidatura (30 días)", u.coste_candidatura ? usd(u.coste_candidatura) : "Sin datos"],
  ];
  filasDeTabla("uso", ["Dato", "Valor"], filas, "");
}

// --- «Avísame» (RF-21.58): los números se quedan al borrar los correos ----------------------------------------------
function pintarAvisame(r) {
  const PLAN = { pase: "Pase de 30 días", paquete: "Paquete de 5 candidaturas" };
  filasDeTabla("avisame", ["Plan", "Clics", "Correos enviados", "Confirmados"],
    r.avisame.map((f) => [PLAN[f.plan], entero(f.clics), entero(f.correos), entero(f.confirmados)]), "");
  pintarVenta(r.avisame_venta);
}

// «Avisar a quien lo pidió» (RF-21.54): dos pulsaciones, porque los correos no se pueden retirar.
function pintarVenta(v) {
  const boton = $("avisar-venta");
  const cancelar = $("avisar-venta-no");
  const correos = v.por_avisar === 1 ? "1 correo" : `${entero(v.por_avisar)} correos`;
  const frases = [v.abierta ? `Confirmados por avisar: ${entero(v.por_avisar)}. Cada uno recibe un solo correo y se borra su dirección.`
    : `Confirmados por avisar: ${entero(v.por_avisar)}. Se les podrá avisar cuando abras la venta.`];
  if (v.sin_salir) frases.push(`En camino o sin salir: ${entero(v.sin_salir)}. No se reintentan y se borran a los 6 meses.`);
  $("venta").textContent = frases.join(" ");
  boton.textContent = "Avisar a quien lo pidió";
  boton.hidden = !v.abierta || !v.por_avisar;
  cancelar.hidden = true;
  cancelar.onclick = () => pintarVenta(v);
  boton.onclick = () => {
    boton.textContent = `Sí, enviar ${correos}`;
    cancelar.hidden = false;
    boton.onclick = async () => {
      boton.disabled = true;
      const r = await api("/api/costes/avisar-venta", { metodo: "POST" });
      boton.disabled = false;
      if (!r.ok) return avisar(r.motivo, true);
      boton.hidden = true;
      cancelar.hidden = true;
      $("venta").textContent = "Enviando. Recarga en un momento para ver cuántos quedan.";
    };
  };
}

// --- La traza por candidatura (RF-17.56): solo las del propio administrador, 30 días ----------------------------------
const segundos = (ms) => `${(Number(ms) / 1000).toLocaleString("es-ES", { maximumFractionDigits: 1 })} s`;

// El texto que entró o salió: JSON sangrado si lo es; si no, tal cual. Siempre como texto, nunca como HTML.
function sangrar(texto) {
  if (texto === null) return "Sin respuesta: la llamada falló antes de recibirla.";
  try {
    return JSON.stringify(JSON.parse(texto), null, 2);
  } catch (e) {
    return texto;
  }
}

function textoAbierto(titulo, texto) {
  const pre = nodo("pre", sangrar(texto));
  pre.className = "cv-texto";
  const bloque = nodo("div");
  bloque.append(nodo("h3", titulo), pre);
  return bloque;
}

// Una fila por llamada: la línea de números siempre a la vista y, al abrirla, la entrada y la salida.
function pintarTraza(d) {
  const t = d.total;
  $("traza-suma").textContent = `${entero(t.llamadas)} llamadas · ${segundos(t.latencia_ms)} · ${usd(t.coste)}`;
  $("traza").replaceChildren(...d.llamadas.map((ll, i) => {
    const pensado = ll.tokens_pensamiento === null ? "" : `, de ellos ${entero(ll.tokens_pensamiento)} de pensamiento`;
    const fila = nodo("details");
    fila.className = "leer";
    fila.append(
      nodo("summary", `${i + 1} · ${ll.agente} · ${ll.modelo} · ${segundos(ll.latencia_ms)} · ` +
        `${entero(ll.tokens_entrada)} tokens de entrada · ${entero(ll.tokens_salida)} de salida${pensado} · ` +
        `${usd(ll.coste)} · ${ll.resultado}`),
      textoAbierto("Entrada", ll.entrada), textoAbierto("Salida", ll.salida));
    return fila;
  }));
}

async function elegirTraza() {
  const r = await api(`/api/costes/trazas/${$("traza-candidatura").value}`);
  if (!r.ok) return avisar(r.motivo, true);
  pintarTraza(r.datos);
}

async function cargarTrazas() {
  const r = await api("/api/costes/trazas");
  if (!r.ok) return avisar(r.motivo, true);
  const lista = r.datos.candidaturas;
  $("sin-traza").hidden = lista.length > 0;
  $("traza-panel").hidden = lista.length === 0;
  if (!lista.length) return;
  const dia = (iso) => new Date(iso).toLocaleDateString("es-ES", { day: "numeric", month: "short" });
  $("traza-candidatura").replaceChildren(...lista.map((c) => {
    const o = nodo("option", `${c.titulo || "Sin puesto"} · ${c.empresa || "Sin empresa"} · ${dia(c.creada_en)}`);
    o.value = c.id;
    return o;
  }));
  await elegirTraza();
}

$("traza-candidatura").addEventListener("change", elegirTraza);

async function refrescar() {
  const r = await api("/api/costes");
  if (!r.ok) return avisar(r.motivo, true);
  pintarTopes(r.datos.topes);
  await pintarPrecios();
}

async function cargar() {
  if (!(await arrancarAdmin())) return;
  const r = await fetch("/api/costes");
  if (!r.ok) {
    $("aviso").className = "error";
    $("aviso").textContent = r.status === 403 ? "Solo para administradores." : `Error ${r.status}`;
    return;
  }
  const datos = await r.json();
  pintar(datos);
  pintarTopes(datos.topes);
  await pintarPrecios();
  pintarUsoAgregado(datos.uso);
  pintarAvisame(datos);
  await pintarCodigos();
  await cargarTrazas();
}

cargar();
