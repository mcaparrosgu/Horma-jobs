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
    const fila = nodo("li", null, "linea");
    const texto = nodo("p", TIPOS_CONSENTIMIENTO[c.tipo] || c.tipo, "dato");
    texto.append(nodo("span", ` · permiso dado el ${fechaCorta(c.dado_en)}`, "suave"));
    fila.append(texto);
    fila.append(boton("Retirar", async () => {
      const q = await api(`/api/cuenta/consentimientos/${c.id}/retirar`, { metodo: "POST" });
      if (q.ok) pintarConsentimientos();
      else avisar(q.motivo, true);
    }, "boton-texto"));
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

// Quién ha entrado (RF-21.21): el nombre que ya está guardado y el correo de la sesión; sin nombre, solo el correo.
async function pintarQuien(correo) {
  const r = await api("/api/perfil/contacto");
  const nombre = r.ok ? r.datos.nombre : null;
  if (!nombre && !correo) return;
  $("cuenta-quien").textContent = nombre || correo;
  $("cuenta-entrada").textContent = nombre && correo ? `${correo} · entras con Google` : "entras con Google";
}

async function pintarEnvio() {
  const r = await api("/api/envio");
  if (!r.ok) return;
  $("envio-estado").textContent = `· ${!r.datos.activo ? "apagado" : r.datos.pausado ? "en pausa" : "encendido"}`;
}

// «Tus compras» (spec 019, RF-19.14): solo si ha comprado algo. El botón de desistir va a la vista, sin plegar.
async function pintarCompras() {
  const r = await api("/api/compras");
  if (!r.ok || !r.datos.length) return;
  const lista = $("lista-compras");
  for (const c of r.datos) {
    const fila = nodo("li", null, "compra");
    const dato = nodo("p", c.titulo, "dato");
    dato.append(nodo("span", ` · ${fechaCorta(c.fecha)} · ${c.precio} · ${c.estado}`, "suave"));
    fila.append(dato);
    const acciones = nodo("div", null, "fila");
    if (c.factura_url) {
      const ver = nodo("a", "Ver la factura", "boton boton-texto");
      ver.href = c.factura_url;
      ver.target = "_blank";
      ver.rel = "noopener";
      acciones.append(ver);
    }
    if (c.desistir_url) {
      const desistir = nodo("a", "Desistir del contrato aquí", "boton secundario");
      desistir.href = c.desistir_url;
      acciones.append(desistir);
    }
    if (acciones.children.length) fila.append(acciones);
    if (c.sin_devolucion) fila.append(nodo("p", c.sin_devolucion, "suave"));
    lista.append(fila);
  }
  $("compras").hidden = false;
}

function activarBorrado() {
  $("borrar").addEventListener("click", async () => {
    $("confirmar").hidden = false;
    $("borrar").hidden = true;
    $("palabra").focus();
    const r = await api("/api/cuenta/baja");   // lo comprado que perdería (spec 019, RF-19.26)
    const texto = r.ok ? r.datos.pierdes : null;
    $("pierdes").textContent = texto || "";
    $("pierdes").hidden = !texto;
  });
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
  pintarQuien(yo.correo);
  pintarEnvio();
  pintarCompras();
  activarBorrado();
  $("salir").addEventListener("click", async () => {
    await fetch("/auth/logout", { method: "POST", headers: { "X-CSRF-Token": csrf } });
    location.href = "/";
  });
  const { tengo, forma, estado } = formularioCodigo(async () => {});
  const linea = nodo("div", null, "linea");
  linea.append(nodo("p", tengo.textContent, "dato"), tengo);
  tengo.className = "boton-texto";
  tengo.setAttribute("aria-label", `Usarlo: ${tengo.textContent.toLowerCase()}`);
  tengo.textContent = "Usarlo";
  $("codigo").append(linea, forma, estado);
  pintarConsentimientos();
})();
