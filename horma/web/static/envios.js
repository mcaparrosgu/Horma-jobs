// Medición de destinos. Todo lo que viene de la API se pinta con textContent: nunca como HTML.
const entero = (n) => Number(n).toLocaleString("es-ES");

function pintar(r) {
  const t = $("tabla");
  t.replaceChildren();
  const cabecera = nodo("tr");
  ["Portal", "Ofertas", "Exige cuenta"].forEach((c) => cabecera.append(nodo("th", c)));
  const encabezado = nodo("thead");
  encabezado.append(cabecera);
  const cuerpo = nodo("tbody");
  r.filas.forEach((f) => {
    const tr = nodo("tr");
    tr.append(nodo("td", f.portal), nodo("td", entero(f.ofertas)),
      nodo("td", f.automatico ? (f.exige_cuenta ? "Sí" : "No") : "—"));
    cuerpo.append(tr);
  });
  t.append(encabezado, cuerpo);
  $("resumen").textContent = `${entero(r.total)} ofertas: ${entero(r.automaticas)} con canal automático ` +
    `(${entero(r.exigen_cuenta)} exigen cuenta) y ${entero(r.no_automaticas)} no automáticas.`;
  const motivos = $("motivos");
  motivos.replaceChildren();
  (r.motivos || []).forEach((x) => motivos.append(nodo("li", `${x.motivo} ${entero(x.ofertas)}`)));
  $("motivos-bloque").hidden = !(r.motivos || []).length;
  $("resultado").hidden = false;
}

async function medir() {
  const boton = $("medir");
  boton.disabled = true;
  $("aviso").className = "";
  $("aviso").textContent = "Midiendo… puede tardar un minuto.";
  try {
    const r = await fetch("/api/admin/envios/medicion");
    if (!r.ok) {
      $("aviso").className = "error";
      $("aviso").textContent = r.status === 403 ? "Solo para administradores." : `Error ${r.status}`;
      return;
    }
    $("aviso").textContent = "";
    pintar(await r.json());
  } catch {
    $("aviso").className = "error";
    $("aviso").textContent = "No se pudo medir. Prueba otra vez.";
  } finally {
    boton.disabled = false;
  }
}

async function cargarEstado() {
  const t = TEXTOS.envio.admin;
  const r = await api("/api/admin/envios/estado");
  if (!r.ok) { $("aviso-envios").textContent = r.motivo; return; }
  $("aviso-envios").textContent = "";
  const { apagado, portales } = r.datos;
  $("apagado-estado").textContent = apagado ? t.estaApagado : t.estaEncendido;
  const boton = $("apagado");
  boton.hidden = false;
  boton.textContent = apagado ? t.encender : t.apagar;
  boton.onclick = () => mandar("/api/admin/envios/apagado", "PUT", { apagado: !apagado });

  const cabecera = nodo("tr");
  t.columnas.forEach((c) => cabecera.append(nodo("th", c)));
  const encabezado = nodo("thead");
  encabezado.append(cabecera);
  const cuerpo = nodo("tbody");
  const nombreDePortal = (portal) => t.nombres[portal] || portal;
  portales.forEach((p) => {
    const tr = nodo("tr");
    const visto = p.comprobado_en ? new Date(p.comprobado_en).toLocaleString("es-ES") : t.nunca;
    tr.append(nodo("td", nombreDePortal(p.portal)), nodo("td", p.en_pausa ? t.enPausa : t.enMarcha), nodo("td", visto),
      nodo("td", p.ultimo_fallo || "—"));
    cuerpo.append(tr);
  });
  if (!portales.length) {
    const td = nodo("td", t.sinPortales);
    td.colSpan = t.columnas.length;
    const tr = nodo("tr");
    tr.append(td);
    cuerpo.append(tr);
  }
  $("portales").replaceChildren(encabezado, cuerpo);
  // Fuera de la tabla: en el móvil, una columna con botón queda escondida tras el desplazamiento.
  $("reactivar").replaceChildren(...portales.filter((p) => p.en_pausa).map((p) => {
    const b = nodo("button", `${t.reactivar}: ${nombreDePortal(p.portal)}`, "secundario");
    b.type = "button";
    b.onclick = () => mandar(`/api/admin/envios/portales/${encodeURIComponent(p.portal)}/reactivar`, "POST");
    return b;
  }));
}

async function mandar(ruta, metodo, cuerpo) {
  const r = await api(ruta, { metodo, cuerpo });
  if (!r.ok) { $("aviso-envios").textContent = r.motivo; return; }
  await cargarEstado();
}

(async () => {
  if (!(await arrancarAdmin())) return;
  cargarEstado();
  $("medir").addEventListener("click", medir);
})();
