// Configuración (RF-15.17 y RF-15.18): consentimientos, tus datos y enlaces legales. Solo preferencias de comodidad.
const TIPOS_CONSENTIMIENTO = {};   // el texto de cada tipo llega con su función (T21 y siguientes)

function fechaCorta(iso) {
  return new Date(iso).toLocaleDateString("es-ES", { day: "numeric", month: "long", year: "numeric" });
}

async function pintarConsentimientos() {
  const caja = $("consentimientos");
  const r = await api("/api/cuenta/consentimientos");
  if (!r.ok) return avisar(r.motivo, true);
  if (!r.datos.length) {
    caja.replaceChildren(nodo("p", "Aún no has dado ningún consentimiento. Te lo pediremos antes de usar un dato que lo necesite.", "suave"));
    return;
  }
  const lista = nodo("ul", null, "lista-enlaces");
  for (const c of r.datos) {
    const fila = nodo("li", null, "fila");
    fila.append(nodo("span", `${TIPOS_CONSENTIMIENTO[c.tipo] || c.tipo} · dado el ${fechaCorta(c.dado_en)}`));
    fila.append(boton("Retirar", async () => {
      const q = await api(`/api/cuenta/consentimientos/${c.id}/retirar`, { metodo: "POST" });
      if (q.ok) pintarConsentimientos();
      else avisar(q.motivo, true);
    }, "secundario"));
    lista.append(fila);
  }
  caja.replaceChildren(lista);
}

function boton(texto, alClic, clase) {
  const b = nodo("button", texto, clase);
  b.type = "button";
  b.addEventListener("click", alClic);
  return b;
}

function activarBorrado() {
  $("borrar").addEventListener("click", () => { $("confirmar").hidden = false; $("borrar").hidden = true; $("palabra").focus(); });
  $("cancelar").addEventListener("click", () => { $("confirmar").hidden = true; $("borrar").hidden = false; $("palabra").value = ""; });
  $("confirmar-borrar").addEventListener("click", async () => {
    const r = await api("/api/cuenta/baja", { metodo: "POST", cuerpo: { confirmacion: $("palabra").value } });
    if (r.ok) location.href = "/";
    else avisar(r.motivo, true);
  });
}

(async () => {
  if (!(await arrancar(null))) return;
  activarBorrado();
  pintarConsentimientos();
})();

// «Incluir preguntas difíciles» (spec 016, RF-16.7b): apagado de fábrica.
(async () => {
  const r = await api("/api/entrevista");
  if (!r.ok) return;
  $("ajustes-entrevista").hidden = false;
  $("dificiles-texto").textContent = TEXTOS.entrevista.ajusteDificiles;
  $("dificiles-ayuda").textContent = TEXTOS.entrevista.ajusteAyuda;
  const caja = $("dificiles");
  caja.checked = r.datos.dificiles;
  caja.addEventListener("change", async () => {
    const p = await api("/api/entrevista/ajustes", { metodo: "PUT", cuerpo: { dificiles: caja.checked } });
    if (!p.ok) { caja.checked = !caja.checked; avisar(p.motivo, true); }
  });
})();
