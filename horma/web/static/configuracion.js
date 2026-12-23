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
      if (q.ok) { pintarConsentimientos(); pintarEnvio(); }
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

// «Horma envía por ti» (spec 011, RF-11.5 a 11.5c). Cada cambio se guarda al momento.
async function guardarEnvio(ruta, metodo, cuerpo) {
  const r = await api(ruta, { metodo, cuerpo });
  if (r.ok) avisar(TEXTOS.envio.guardado);
  else avisar(r.motivo, true);
  await pintarEnvio();
  pintarConsentimientos();
}

function filaPais(pais, valor) {
  const fila = nodo("div", null, "fila fila-pais");
  fila.dataset.pais = pais;
  const puedo = casilla(TEXTOS.envio.puedo, valor.puedo);
  const patrocinio = casilla(TEXTOS.envio.patrocinio, valor.patrocinio);
  fila.append(nodo("strong", nombrePais(pais)), puedo, patrocinio, boton(TEXTOS.envio.eliminar, () => fila.remove(), "secundario"));
  fila.valor = () => ({ puedo: puedo.firstChild.checked, patrocinio: patrocinio.firstChild.checked });
  return fila;
}

function bloquePermiso(e) {
  const caja = nodo("fieldset", null, "grupo");
  caja.append(nodo("legend", TEXTOS.envio.permiso), nodo("p", e.textos.permiso_trabajo[0], "suave"));
  const filas = nodo("div");
  filas.append(...Object.entries(e.permiso_trabajo).map(([p, v]) => filaPais(p, v)));
  const pais = nodo("select");
  pais.setAttribute("aria-label", TEXTOS.envio.pais);
  pais.append(...PAISES_PERMISO.map((p) => {
    const o = nodo("option", nombrePais(p));
    o.value = p;
    return o;
  }));
  const acciones = nodo("div", null, "fila");
  acciones.append(pais, boton(TEXTOS.envio.anadirPais, () => {
    if (!filas.querySelector(`[data-pais="${pais.value}"]`)) filas.append(filaPais(pais.value, { puedo: false, patrocinio: false }));
  }, "secundario"), boton(TEXTOS.envio.guardarPermiso, () => {
    const paises = Object.fromEntries([...filas.children].map((f) => [f.dataset.pais, f.valor()]));
    guardarEnvio("/api/envio/permiso", "PUT", { paises, version: e.version });
  }));
  caja.append(filas, acciones);
  return caja;
}

const PAISES_PERMISO = ["ES", "PT", "FR", "DE", "IT", "NL", "BE", "LU", "IE", "AT", "GB", "CH", "DK", "SE", "NO", "FI",
  "PL", "CZ", "SK", "HU", "RO", "BG", "GR", "HR", "SI", "EE", "LV", "LT", "MT", "CY", "IS",
  "US", "CA", "MX", "AR", "CO", "CL", "PE", "UY", "BR"];

function bloquePuestos(e) {
  const caja = nodo("fieldset", null, "grupo");
  caja.append(nodo("legend", TEXTOS.envio.puestos));
  if (!e.puestos.length) caja.append(nodo("p", TEXTOS.envio.sinPuestos, "suave"));
  const lista = nodo("ul", null, "terminos");
  for (const p of e.puestos) {
    const li = nodo("li");
    li.append(casilla(p.puesto, p.activo, (activo) => guardarEnvio("/api/envio/puestos", "PUT", { puesto: p.puesto, activo })),
      boton(TEXTOS.envio.eliminar, () => guardarEnvio(`/api/envio/puestos?puesto=${encodeURIComponent(p.puesto)}`, "DELETE"), "secundario"));
    lista.append(li);
  }
  caja.append(lista);
  return caja;
}

async function pintarEnvio() {
  const r = await api("/api/envio");
  if (!r.ok) return;
  const e = r.datos;
  $("ajustes-envio").hidden = false;
  if (location.hash === "#ajustes-envio") $("ajustes-envio").scrollIntoView();
  const ajuste = (cambios) => guardarEnvio("/api/envio/ajustes", "PUT", cambios);

  const interruptor = casilla(TEXTOS.envio.interruptor, e.activo, async (activo) => {
    await cambiarEnvio(activo);
    await pintarEnvio();
    pintarConsentimientos();
  });

  const numeros = nodo("div", null, "rejilla");
  const minimo = entradaNumero(e.compatibilidad_minima, 0, 100);
  minimo.addEventListener("change", () => ajuste({ compatibilidad_minima: Number(minimo.value) }));
  const tope = entradaNumero(e.tope_diario, 1, 10);
  tope.addEventListener("change", () => ajuste({ tope_diario: Number(tope.value) }));
  const hora = nodo("input");
  hora.type = "time";
  hora.value = e.hora;
  hora.addEventListener("change", () => hora.value && ajuste({ hora: hora.value }));
  numeros.append(campo(TEXTOS.envio.minimo, minimo), campo(TEXTOS.envio.tope, tope), campo(TEXTOS.envio.hora, hora));

  const dias = nodo("fieldset", null, "grupo");
  dias.append(nodo("legend", TEXTOS.envio.dias));
  const semana = nodo("div", null, "fila");
  semana.append(...["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"].map((nombre, i) =>
    casilla(nombre, e.dias.includes(i + 1), (si, control) => {
      const elegidos = si ? [...e.dias, i + 1] : e.dias.filter((d) => d !== i + 1);
      if (!elegidos.length) { control.checked = true; return; }
      ajuste({ dias: elegidos });
    })));
  dias.append(semana);

  const datos = casilla(TEXTOS.envio.guardarDatos, e.guardar_datos,
    (activo) => guardarEnvio("/api/envio/guardar-datos", "PUT", { activo, version: e.version }));

  const partes = [interruptor, nodo("p", TEXTOS.envio.ayuda, "suave"), numeros, dias,
    grupoReutilizar(e.reutilizar, (reutilizar) => ajuste({ reutilizar })), bloquePuestos(e), bloquePermiso(e),
    datos, nodo("p", e.textos.guardar_datos_envio[0], "suave")];

  if (e.direccion) {
    const fila = nodo("div", null, "fila");
    fila.append(nodo("span", TEXTOS.envio.tuDireccion(e.direccion)), boton(TEXTOS.envio.copiar, async () => {
      await navigator.clipboard.writeText(e.direccion);
      avisar(TEXTOS.envio.copiada);
    }, "secundario"));
    partes.push(fila);
  }
  const respuestas = nodo("a", TEXTOS.envio.respuestas);
  respuestas.href = "/perfil/entrevista";
  partes.push(nodo("p"));
  partes[partes.length - 1].append(respuestas);

  if (e.activo) {
    const fila = nodo("div", null, "fila");
    fila.append(boton(e.pausado ? TEXTOS.envio.reanudar : TEXTOS.envio.pausar, () => ajuste({ pausado: !e.pausado }), "secundario"),
      boton(TEXTOS.envio.parar, async () => {
        await guardarEnvio("/api/envio/parar", "POST");
        avisar(TEXTOS.envio.parado);
      }, "secundario"));
    partes.push(fila);
  }
  $("envio-cuerpo").replaceChildren(...partes);
}

(async () => {
  if (!(await arrancar("/cuenta"))) return;
  activarBorrado();
  $("salir").addEventListener("click", async () => {
    await fetch("/auth/logout", { method: "POST", headers: { "X-CSRF-Token": csrf } });
    location.href = "/";
  });
  pintarConsentimientos();
  pintarEnvio();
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
