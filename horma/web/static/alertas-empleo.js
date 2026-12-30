// «Alertas de empleo» (spec 011, RF-11.36i y 11.36j; D-215 y D-309): la dirección de Horma y, con ella, la
// guía de reenvío por portal. Crear la dirección no activa el envío.
let elegido = "indeed";
let datos = null;

function boton(texto, alClic, clase) {
  const b = nodo("button", texto, clase);
  b.type = "button";
  b.addEventListener("click", alClic);
  return b;
}

function pintarDireccion() {
  const t = TEXTOS.alertas;
  const partes = [nodo("p", t.paraQue)];
  if (datos.correo) partes.push(nodo("p", t.copiaAlTuyo(datos.correo), "suave"));
  else {
    const aviso = nodo("p", t.sinCorreo, "suave");
    const enlace = nodo("a", t.sinCorreoDonde);
    enlace.href = "/perfil";
    aviso.append(enlace, t.sinCorreoPorQue);
    partes.push(aviso);
  }
  if (datos.direccion) {
    const fila = nodo("div", null, "linea");
    fila.append(nodo("p", datos.direccion, "dato"), boton(t.copiar, async () => {
      await navigator.clipboard.writeText(datos.direccion);
      avisar(t.copiada);
    }, "secundario"));
    partes.push(fila);
  } else if (datos.correo) {
    const crear = boton(t.crear, async () => {
      crear.disabled = true;
      const r = await api("/api/envio/direccion", { metodo: "POST" });
      if (!r.ok) { crear.disabled = false; return avisar(r.motivo, true); }
      await cargar();
      avisar(t.creada);
    });
    const fila = nodo("div", null, "fila");
    fila.append(crear);
    partes.push(fila);
  }
  $("direccion-cuerpo").replaceChildren(...partes);
}

function listaDePasos(pasos) {
  const lista = nodo("ol");
  for (const paso of pasos) {
    const li = nodo("li", typeof paso === "string" ? paso : paso.texto);
    if (paso.imagen) {
      const img = nodo("img", null, "captura-guia");
      img.src = paso.imagen;
      img.alt = paso.alt;
      img.loading = "lazy";
      li.append(img);
    }
    lista.append(li);
  }
  return lista;
}

function pintarGuia() {
  const t = TEXTOS.alertas;
  const portal = TEXTOS.portales[elegido];
  for (const p of $("portales").children) {
    const activa = p.dataset.portal === elegido;
    p.setAttribute("aria-selected", String(activa));
    p.classList.toggle("activa", activa);
  }
  const caja = nodo("div");
  caja.setAttribute("role", "tabpanel");
  caja.setAttribute("aria-labelledby", `portal-${elegido}`);
  const ultima = datos.portales[elegido].ultima;
  const fecha = ultima && new Date(ultima).toLocaleDateString("es-ES", { day: "2-digit", month: "2-digit" });
  caja.append(nodo("p", fecha ? t.llega(fecha) : t.esperando, "dato estado-alerta"));
  caja.append(nodo("h3", t.crearEn(portal)), listaDePasos(t.portales[elegido]));
  const remitente = t.remitentes[elegido];
  caja.append(nodo("h3", t.reenviar), nodo("p", t.remitente(remitente), "suave"));
  for (const c of t.correos) {
    caja.append(nodo("h4", c.nombre), listaDePasos(c.pasos(datos.direccion, remitente)));
  }
  caja.append(nodo("h3", t.despues), nodo("p", t.despuesTexto()));
  $("guia-cuerpo").replaceChildren(caja);
}

function crearPestanas() {
  for (const portal of Object.keys(datos.portales)) {
    const p = boton(TEXTOS.portales[portal], () => { elegido = portal; pintarGuia(); }, "pestana");
    p.id = `portal-${portal}`;
    p.dataset.portal = portal;
    p.setAttribute("role", "tab");
    $("portales").append(p);
  }
}

// «Ya llega tu alerta de <portal>», una sola vez (RF-11.36j).
async function avisarDeLasNuevas() {
  const nuevas = Object.keys(datos.portales).filter((p) => datos.portales[p].nueva);
  if (!nuevas.length) return;
  elegido = nuevas[0];
  avisar(TEXTOS.alertas.yaLlega(nuevas.map((p) => TEXTOS.portales[p])));
  for (const p of nuevas) {
    await api("/api/perfil/avisos/visto", { metodo: "PUT", cuerpo: { clave: `alerta-vista:${p}`, huella: "si" } });
  }
}

async function cargar() {
  const r = await api("/api/alertas");
  if (!r.ok) return avisar(r.motivo, true);
  datos = r.datos;
  $("alertas").hidden = false;
  if (!$("portales").children.length) crearPestanas();
  pintarDireccion();
  await avisarDeLasNuevas();
  $("guia").hidden = !datos.direccion;
  if (datos.direccion) pintarGuia();
}

(async () => {
  if (!(await arrancar("/cuenta"))) return;
  await cargar();
})();
