// Cuenta (RF-15.17, RF-20.24, RF-15.18 y RF-15.29): correo de ofertas, consentimientos, tus datos y enlaces legales. Solo preferencias de comodidad.
const TIPOS_CONSENTIMIENTO = {
  envio: "Horma envía por ti", guardar_datos_envio: "Guardar datos para otros envíos",
  permiso_trabajo: "Permiso de trabajo", dictado_nube: "Dictado por voz en la nube",
  cv_original: "Guardar el archivo original de tus documentos",
  nombre_entidad: "El nombre de la entidad de tus voluntariados",
  correo_ofertas: "Correo con tus ofertas nuevas",
};
const FRECUENCIAS = [["semanal", "Cada semana"], ["diario", "Cada día"]];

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
      if (q.ok) { pintarConsentimientos(); pintarCorreoOfertas(); }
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

// «Cada semana» o «Cada día» (RF-15.29): una sola elección.
function opcionesFrecuencia(marcada, alElegir) {
  const caja = nodo("fieldset");
  caja.setAttribute("aria-label", "Cada cuánto");
  const fila = nodo("div", null, "fila");
  for (const [valor, texto] of FRECUENCIAS) {
    const l = nodo("label", null, "casilla");
    const i = nodo("input");
    i.type = "radio";
    i.name = "frecuencia-correo";
    i.value = valor;
    i.checked = valor === marcada;
    i.addEventListener("change", () => alElegir(valor));
    l.append(i, nodo("span", texto));
    fila.append(l);
  }
  caja.append(fila);
  return caja;
}

async function guardarCorreoOfertas(frecuencia) {
  const r = await api("/api/cuenta/correo-ofertas", { metodo: "PUT", cuerpo: { frecuencia } });
  if (!r.ok) avisar(r.motivo, true);
  pintarCorreoOfertas();
  pintarConsentimientos();
}

// Apagado de fábrica; encenderlo es dar el permiso, con el texto delante. El texto lo da el servidor: se guarda tal cual.
async function pintarCorreoOfertas() {
  const caja = $("correo-ofertas");
  const r = await api("/api/cuenta/correo-ofertas");
  if (!r.ok) return avisar(r.motivo, true);
  const { frecuencia, correo, rebotado, textos } = r.datos;
  const encendido = frecuencia !== "nunca";
  const fila = nodo("div", null, "linea");
  const cada = FRECUENCIAS.find(([v]) => v === frecuencia)?.[1].toLowerCase();
  const estado = nodo("p", encendido ? "Activado" : "Apagado", "dato");
  if (encendido) estado.append(nodo("span", correo ? ` · ${cada}, a ${correo}` : ` · ${cada}`, "suave"));
  fila.append(estado);
  const partes = [fila];
  if (rebotado) {
    partes.push(nodo("p", "Lo hemos apagado: un correo a tu dirección volvió o se marcó como no deseado. "
      + "Revisa tu correo de contacto antes de activarlo.", "suave"));
  }
  if (!correo) {
    const aviso = nodo("p", "Para recibirlo, añade tu correo de contacto en ", "suave");
    const enlace = nodo("a", "Tu perfil");
    enlace.href = "/perfil";
    aviso.append(enlace, ".");
    partes.push(aviso);
  }
  if (encendido) {
    fila.append(boton("Apagar", () => guardarCorreoOfertas("nunca"), "boton-texto"));
    if (correo) partes.push(opcionesFrecuencia(frecuencia, guardarCorreoOfertas), nodo("p", textos[frecuencia], "suave"));
  } else if (correo) {
    let elegida = "semanal";
    const permiso = nodo("p", textos[elegida], "suave");
    const forma = nodo("div");
    forma.hidden = true;
    const activar = boton("Activar", () => { forma.hidden = false; activar.hidden = true; }, "boton-texto");
    activar.setAttribute("aria-label", "Activar el correo con tus ofertas nuevas");
    const botones = nodo("div", null, "fila");
    botones.append(boton("Sí, envíamelas", () => guardarCorreoOfertas(elegida)),
      boton("Cancelar", () => { forma.hidden = true; activar.hidden = false; }, "secundario"));
    forma.append(opcionesFrecuencia(elegida, (v) => { elegida = v; permiso.textContent = textos[v]; }), permiso, botones);
    fila.append(activar);
    partes.push(forma);
  }
  caja.replaceChildren(...partes);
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
    if (c.factura_url) {   // la compra a la izquierda y su factura a la derecha, como «Ajustar» o «Usarlo»
      const linea = nodo("div", null, "linea");
      const ver = nodo("a", "Ver la factura", "boton boton-texto");
      ver.href = c.factura_url;
      ver.target = "_blank";
      ver.rel = "noopener";
      linea.append(dato, ver);
      fila.append(linea);
    } else {
      fila.append(dato);
    }
    const acciones = nodo("div", null, "fila");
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
  pintarCorreoOfertas();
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
