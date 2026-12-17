// Tablero de candidaturas (RF-3.10): una columna por estado; «Cerradas» va plegada.
// Un solo estado visible por candidatura (RF-10.7): las columnas del servidor se reagrupan aquí.
const EN_ESPERA = ["En espera", "Guardada"];   // solo salen si hay alguna (RF-17.20 y 17.21)
const COLUMNAS = [...EN_ESPERA, ...ESTADOS_VISIBLES, "No se pudo preparar"];
let temporizador = null;
let busqueda = "";   // solo filtra lo ya cargado
let cargadas = null;

function tarjetaCandidatura(c) {
  const li = nodo("li", null, "tarjeta");
  const enlace = nodo("a", c.titulo || "Oferta sin título", "titulo-oferta");
  enlace.href = `/candidaturas/${c.id}`;
  li.append(nodo("h3"));
  li.firstChild.append(enlace);
  li.append(nodo("p", c.empresa || "Empresa sin indicar"));
  const visible = estadoVisible(c.estado, c.preparacion, c.espera);
  const apagado = visible === "Preparando" || EN_ESPERA.includes(visible);
  li.append(nodo("span", visible, visible === "No se pudo preparar" ? "estado error" : apagado ? "estado apagado" : "estado bien"));
  if (c.estado === "cerrada" && c.motivo_cierre) li.append(nodo("span", MOTIVOS_CIERRE[c.motivo_cierre] || c.motivo_cierre, "estado apagado"));
  li.append(nodo("p", `Último cambio: ${fecha(c.actualizado_en)}`, "suave"));
  if (c.estado === "borrador" && c.preparacion === "en_espera") li.append(bloqueEnEspera(c, cargar));
  return li;
}

function columna(col) {
  const n = col.candidaturas.length;
  const titulo = `${col.estado} (${n})`;
  const lista = nodo("ul", null, "lista");
  lista.append(...col.candidaturas.map(tarjetaCandidatura));
  if (!n) lista.append(nodo("li", "Ninguna.", "suave"));
  if (col.estado === "Cerrada") {
    const d = nodo("details", null, "columna columna-cerrada");
    d.append(nodo("summary", titulo), lista);
    return d;
  }
  const s = nodo("section", null, "columna");
  s.append(nodo("h2", titulo), lista);
  return s;
}

async function cargar() {
  clearTimeout(temporizador);
  const [r] = await Promise.all([api("/api/candidaturas"), leerUso()]);
  pintarUso();
  if (!r.ok) return avisar(r.motivo, true);
  const { total, columnas } = r.datos;
  cargadas = { total, columnas };
  pintar();
  if (columnas.some((c) => c.candidaturas.some((x) => x.preparacion === "en_curso"))) {
    temporizador = setTimeout(cargar, 3000);
  }
}

// Arriba (RF-17.14 a 17.18): cuántas le quedan y hasta cuándo, nunca dinero. Y la pregunta de las guardadas.
function pintarUso() {
  const u = usoActual;
  const panel = $("uso");
  panel.hidden = !u;
  $("guardadas").hidden = !(u && u.guardadas);
  if (!u) return;
  const lineas = [...lineasDeUso(u), textoDeMargen(u)].filter(Boolean);
  panel.replaceChildren(...lineas.map((t) => nodo("p", t)));
  if (u.aviso === "sin_plan") panel.append(accionesGratuito(cargar));
  else panel.append(nodo("p", USO.soloCuentan, "suave"));
  if (!u.guardadas) return;
  const pregunta = preguntaDeGuardadas(u.guardadas);
  const b = nodo("button", pregunta.boton, "primario-mov");
  b.type = "button";
  b.addEventListener("click", async () => {
    b.disabled = true;
    const r = await api("/api/candidaturas/guardadas/preparar", { metodo: "POST" });
    if (!r.ok) avisar(r.motivo, true);
    await cargar();
  });
  $("guardadas").replaceChildren(nodo("p", pregunta.texto), b);
}

function pintar() {
  const { total, columnas } = cargadas;
  const todas = columnas.flatMap((c) => c.candidaturas)
    .filter((c) => coincideBusqueda(busqueda, [c.titulo, c.empresa]));
  const sinResultados = total > 0 && todas.length === 0;
  $("vacio").textContent = sinResultados ? "Ninguna candidatura coincide con la búsqueda." : TEXTOS.sinCandidaturas;
  $("vacio").hidden = total > 0 && !sinResultados;
  const grupos = COLUMNAS.map((estado) => ({
    estado, candidaturas: todas.filter((c) => estadoVisible(c.estado, c.preparacion, c.espera) === estado),
  })).filter((g) => g.candidaturas.length || !(g.estado === "No se pudo preparar" || EN_ESPERA.includes(g.estado)));
  $("tablero").replaceChildren(...grupos.map(columna));
}

$("vista").addEventListener("submit", (e) => e.preventDefault());
$("busqueda").addEventListener("input", () => { busqueda = $("busqueda").value; if (cargadas) pintar(); });

(async () => {
  if (!(await arrancar("/candidaturas"))) return;
  await Promise.all([cargar(), pintarPendientes(), pintarEnvios()]);
})();
