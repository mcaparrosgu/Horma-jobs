// Cuenta (RF-15.17, RF-20.24 y RF-15.18): consentimientos, tus datos y enlaces legales. Solo preferencias de comodidad.
const TIPOS_CONSENTIMIENTO = {
  envio: "Horma envía por ti", guardar_datos_envio: "Guardar datos para otros envíos",
  permiso_trabajo: "Permiso de trabajo", dictado_nube: "Dictado por voz en la nube",
  cv_original: "Guardar el archivo original de tus documentos",
  nombre_entidad: "El nombre de la entidad de tus voluntariados",
};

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
  // RF-21.22: los ajustes del envío tienen su página; los enlaces de antes siguen valiendo.
  if (location.hash === "#ajustes-envio") return location.replace("/envio-automatico");
  const yo = await arrancar("/cuenta");
  if (!yo) return;
  $("cuenta-entrada").textContent = yo.correo ? `Has entrado con ${yo.correo}.` : "Has entrado con tu cuenta de Google.";
  activarBorrado();
  $("salir").addEventListener("click", async () => {
    await fetch("/auth/logout", { method: "POST", headers: { "X-CSRF-Token": csrf } });
    location.href = "/";
  });
  const { tengo, forma, estado } = formularioCodigo(async () => {});
  const botones = nodo("div", null, "acciones-datos");
  botones.append(tengo);
  $("codigo").append(botones, forma, estado);
  pintarConsentimientos();
})();
