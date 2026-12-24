// «Envío automático» (spec 021, RF-21.22 y 21.23; spec 011, RF-11.5 a 11.5c). Cada cambio se guarda al momento.
// El interruptor de esta página es el único que enciende el envío.
function boton(texto, alClic, clase) {
  const b = nodo("button", texto, clase);
  b.type = "button";
  b.addEventListener("click", alClic);
  return b;
}

async function guardarEnvio(ruta, metodo, cuerpo) {
  const r = await api(ruta, { metodo, cuerpo });
  if (r.ok) avisar(TEXTOS.envio.guardado);
  else avisar(r.motivo, true);
  await pintarEnvio();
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

const PAISES_PERMISO = ["ES", "PT", "FR", "DE", "IT", "NL", "BE", "LU", "IE", "AT", "GB", "CH", "DK", "SE", "NO", "FI",
  "PL", "CZ", "SK", "HU", "RO", "BG", "GR", "HR", "SI", "EE", "LV", "LT", "MT", "CY", "IS",
  "US", "CA", "MX", "AR", "CO", "CL", "PE", "UY", "BR"];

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

function listaDePuestos(e) {
  if (!e.puestos.length) return nodo("p", TEXTOS.envio.sinPuestos, "suave");
  const lista = nodo("ul", null, "terminos");
  for (const p of e.puestos) {
    const li = nodo("li");
    li.append(casilla(p.puesto, p.activo, (activo) => guardarEnvio("/api/envio/puestos", "PUT", { puesto: p.puesto, activo })),
      boton(TEXTOS.envio.eliminar, () => guardarEnvio(`/api/envio/puestos?puesto=${encodeURIComponent(p.puesto)}`, "DELETE"), "secundario"));
    lista.append(li);
  }
  return lista;
}

// El interruptor, lo que hace y, con el envío encendido, «Pausar» y «Parar todo».
function partesDeEstado(e, ajuste) {
  const interruptor = casilla(TEXTOS.envio.interruptor, e.activo, async (activo, control) => {
    control.disabled = true;
    await cambiarEnvio(activo);
    await pintarEnvio();
  });
  const partes = [interruptor, nodo("p", TEXTOS.envio.ayuda, "suave")];
  if (e.activo) {
    const fila = nodo("div", null, "fila");
    fila.append(boton(e.pausado ? TEXTOS.envio.reanudar : TEXTOS.envio.pausar, () => ajuste({ pausado: !e.pausado }), "secundario"),
      boton(TEXTOS.envio.parar, async () => {
        await guardarEnvio("/api/envio/parar", "POST");
        avisar(TEXTOS.envio.parado);
      }, "secundario"));
    partes.push(fila);
  }
  return partes;
}

function partesDeCuando(e, ajuste) {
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
  return [numeros, dias];
}

// Cada texto de permiso y de datos, entero y antes del control que cubre (RF-21.60).
function partesDeRespuestas(e, ajuste) {
  const textoDatos = nodo("p", e.textos.guardar_datos_envio[0], "suave");
  const datos = casilla(TEXTOS.envio.guardarDatos, e.guardar_datos,
    (activo) => guardarEnvio("/api/envio/guardar-datos", "PUT", { activo, version: e.version }));
  const partes = [grupoReutilizar(e.reutilizar, (reutilizar) => ajuste({ reutilizar })), bloquePermiso(e), textoDatos, datos];
  if (e.direccion) {
    const fila = nodo("div", null, "fila");
    fila.append(nodo("span", TEXTOS.envio.tuDireccion(e.direccion)), boton(TEXTOS.envio.copiar, async () => {
      await navigator.clipboard.writeText(e.direccion);
      avisar(TEXTOS.envio.copiada);
    }, "secundario"));
    partes.push(fila);
  }
  const respuestas = nodo("a", TEXTOS.envio.respuestas);
  respuestas.href = "/entrevista";
  const enlace = nodo("p");
  enlace.append(respuestas);
  partes.push(enlace);
  return partes;
}

async function pintarEnvio() {
  const r = await api("/api/envio");
  if (!r.ok) return avisar(r.motivo, true);
  const e = r.datos;
  const ajuste = (cambios) => guardarEnvio("/api/envio/ajustes", "PUT", cambios);
  $("envio-ajustes").hidden = false;
  $("envio-estado").replaceChildren(...partesDeEstado(e, ajuste));
  $("cuando-cuerpo").replaceChildren(...partesDeCuando(e, ajuste));
  $("puestos-cuerpo").replaceChildren(listaDePuestos(e));
  $("respuestas-cuerpo").replaceChildren(...partesDeRespuestas(e, ajuste));
}

(async () => {
  if (!(await arrancar("/cuenta"))) return;
  await pintarEnvio();
})();
