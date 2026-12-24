// «Horma envía por ti» (spec 011, RF-11.2 a 11.5c): la ventana de activación, común a Ofertas y «Envío automático».
// Los textos que ella acepta los da el servidor (se guardan tal cual con su consentimiento).

// Cada opción y lo que guarda (RF-20.3): una sola elección, siempre con una marcada.
const REUTILIZAR = [["nunca", TEXTOS.envio.nunca, []], ["misma", TEXTOS.envio.misma, ["misma"]],
                    ["parecida", TEXTOS.envio.parecida, ["misma", "parecida"]]];
let gruposReutilizar = 0;

function casilla(texto, marcada, alCambiar) {
  const l = nodo("label", null, "casilla");
  const i = nodo("input");
  i.type = "checkbox";
  i.checked = marcada;
  if (alCambiar) i.addEventListener("change", () => alCambiar(i.checked, i));
  l.append(i, nodo("span", texto));
  return l;
}

// «Reutilizar respuestas»: tres opciones de una sola elección (RF-20.3).
function grupoReutilizar(marcadas, alCambiar) {
  const caja = nodo("fieldset", null, "grupo");
  caja.append(nodo("legend", TEXTOS.envio.reutilizar));
  const nombre = `reutilizar-${++gruposReutilizar}`;
  const actual = ["parecida", "misma"].find((v) => marcadas.includes(v)) || "nunca";
  let elegidas = [];
  for (const [valor, texto, guarda] of REUTILIZAR) {
    const l = nodo("label", null, "casilla");
    const i = nodo("input");
    i.type = "radio";
    i.name = nombre;
    i.value = valor;
    i.checked = valor === actual;
    if (i.checked) elegidas = guarda;
    i.addEventListener("change", () => {
      elegidas = guarda;
      if (alCambiar) alCambiar(caja.valor());
    });
    l.append(i, nodo("span", texto));
    caja.append(l);
  }
  caja.valor = () => [...elegidas];
  return caja;
}

function entradaNumero(valor, min, max) {
  const i = nodo("input");
  i.type = "number";
  i.min = min;
  i.max = max;
  i.step = 1;
  i.value = valor;
  i.inputMode = "numeric";
  return i;
}

function ventanaDeEnvio() {
  let v = $("ventana-envio");
  if (v) return v;
  v = nodo("dialog", null, "ventana");
  v.id = "ventana-envio";
  v.setAttribute("aria-labelledby", "envio-titulo");
  const cab = nodo("header");
  const titulo = nodo("h3", TEXTOS.envio.titulo, "titulo-oferta");
  titulo.id = "envio-titulo";
  cab.append(titulo);
  const cuerpo = nodo("div", null, "ventana-cuerpo");
  const pie = nodo("div", null, "fila pie-ventana");
  v.append(cab, cuerpo, pie);
  document.body.append(v);
  return v;
}

// Pide la confirmación (RF-11.2c). `encender`: desde el interruptor; con false (desde «Envíala por mí», D-310) solo
// se envía esa oferta. Resuelve true si ella activa; con «Cancelar» no se guarda nada.
async function pedirActivacion(estado, encender) {
  const v = ventanaDeEnvio();
  const [, cuerpo, pie] = v.children;
  const direccion = estado.correo ? await api("/api/envio/direccion", { metodo: "POST" }) : null;
  const textos = nodo("ul", null, "motivos");
  textos.append(...estado.textos.envio.map((t) => nodo("li", t)));

  const minimo = entradaNumero(estado.compatibilidad_minima, 0, 100);
  const tope = entradaNumero(estado.tope_diario, 1, 10);
  const numeros = nodo("div", null, "rejilla");
  numeros.append(campo(TEXTOS.envio.minimo, minimo), campo(TEXTOS.envio.tope, tope));

  const puestos = nodo("fieldset", null, "grupo");
  puestos.append(nodo("legend", TEXTOS.envio.puestos));
  if (!estado.puestos.length) puestos.append(nodo("p", TEXTOS.envio.sinPuestos, "suave"));
  puestos.append(...estado.puestos.map((p) => {
    const l = casilla(p.puesto, p.activo, () => contar());
    l.firstChild.value = p.puesto;
    return l;
  }));
  const marcados = () => [...puestos.querySelectorAll("input:checked")].map((i) => i.value);

  const entran = nodo("details", null, "leer");
  const resumen = nodo("summary");
  const lista = nodo("ul", null, "lista-enlaces");
  entran.append(resumen, lista);
  async function contar() {
    const q = new URLSearchParams({ minimo: String(Number(minimo.value) || 0) });
    const elegidos = marcados();
    for (const p of elegidos.length ? elegidos : [""]) q.append("puesto", p);
    const r = await api(`/api/envio/entran?${q}`);
    const ofertas = r.ok ? r.datos.ofertas : [];
    resumen.textContent = r.ok ? TEXTOS.envio.entran(ofertas.length) : r.motivo;
    lista.replaceChildren(...ofertas.map((o) => nodo("li",
      `${o.titulo || "Sin título"} · ${o.empresa || "Empresa sin indicar"} · ${o.nota}${o.pendiente ? ` · ${TEXTOS.envio.pendiente}` : ""}`)));
  }
  minimo.addEventListener("change", contar);

  const reutilizar = grupoReutilizar(estado.reutilizar);
  const datos = nodo("div");
  if (estado.correo) {
    datos.append(nodo("p", TEXTOS.envio.tuDireccion(direccion?.ok ? direccion.datos.direccion : "")),
      nodo("p", TEXTOS.envio.copias(estado.correo)));
  } else {
    const a = nodo("a", TEXTOS.envio.anadeCorreo);
    a.href = "/perfil/tu-perfil";
    datos.append(a);
  }
  const aviso = nodo("p", "", "error");
  aviso.setAttribute("role", "alert");
  cuerpo.replaceChildren(...(encender ? [] : [nodo("p", TEXTOS.envio.soloEsta)]), textos, entran, numeros, puestos,
    reutilizar, datos, aviso);

  const cancelar = nodo("button", "Cancelar", "secundario");
  cancelar.type = "button";
  const activar = nodo("button", TEXTOS.envio.activar);
  activar.type = "button";
  activar.disabled = !estado.correo;
  pie.replaceChildren(cancelar, activar);
  contar();
  v.showModal();

  return new Promise((resolver) => {
    const fin = (si) => {
      v.removeEventListener("close", alCerrar);
      if (v.open) v.close();
      resolver(si);
    };
    const alCerrar = () => fin(false);   // Escape
    v.addEventListener("close", alCerrar);
    cancelar.addEventListener("click", () => fin(false));
    activar.addEventListener("click", async () => {
      activar.disabled = true;
      const r = await api("/api/envio/activar", {
        metodo: "POST",
        cuerpo: { version: estado.version, encender, compatibilidad_minima: Number(minimo.value),
                  tope_diario: Number(tope.value), reutilizar: reutilizar.valor(), puestos: marcados() } });
      if (r.ok) return fin(true);
      aviso.textContent = r.motivo;
      activar.disabled = false;
    });
  });
}

// El interruptor «Enviar candidaturas por mí»: encender sin haber aceptado nunca abre la ventana (RF-11.2c).
// Devuelve cómo queda.
async function cambiarEnvio(activo) {
  const e = await api("/api/envio");
  if (!e.ok) { avisar(e.motivo, true); return !activo; }
  if (activo && !e.datos.consentido) return pedirActivacion(e.datos, true);
  const r = await api("/api/envio/interruptor", { metodo: "PUT", cuerpo: { activo } });
  if (!r.ok) { avisar(r.motivo, true); return !activo; }
  return activo;
}
