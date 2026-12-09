// «Pendientes de ti» (spec 011, RF-11.10): lo que para un envío, en Candidaturas.
function controlDePendiente(p) {
  if (p.opciones.length) {
    const s = nodo("select");
    s.append(new Option(TEXTOS.envio.pendientes.elige, ""), ...p.opciones.map((o) => new Option(o, o)));
    return s;
  }
  const i = nodo(p.tipo === "texto_largo" ? "textarea" : "input");
  if (p.tipo === "fecha") i.type = "date";
  i.maxLength = 4000;
  return i;
}

async function mandarPendiente(boton, ruta, cuerpo) {
  boton.disabled = true;
  const r = await api(ruta, { metodo: "POST", cuerpo });
  boton.disabled = false;
  if (!r.ok) return avisar(r.motivo, true);
  avisar("");
  await pintarPendientes();
}

function botonDePendiente(texto, clase, alPulsar) {
  const b = nodo("button", texto, clase);
  b.type = "button";
  b.addEventListener("click", () => alPulsar(b));
  return b;
}

function unPendiente(envio, p) {
  const t = TEXTOS.envio.pendientes;
  const ruta = `/api/envio/pendientes/${envio.id}`;
  const caja = nodo("form", null, "pendiente");
  caja.addEventListener("submit", (e) => e.preventDefault());
  caja.append(nodo("p", t.motivos[p.motivo], "suave"), nodo("p", p.etiqueta));
  if (p.enlace) {
    const a = nodo("a", t.politica);
    a.href = p.enlace;
    a.target = "_blank";
    a.rel = "noopener noreferrer";
    caja.append(a);
  }
  const casilla = ["consentimiento", "declaracion"].includes(p.motivo) && p.tipo === "casilla";
  if (casilla) {
    caja.append(botonDePendiente(t.marcar[p.motivo], "secundario",
      (b) => mandarPendiente(b, ruta, { campo: p.campo, valor: "marcada" })));
  } else if (["pregunta", "dato", "consentimiento", "declaracion"].includes(p.motivo)) {
    const control = controlDePendiente(p);
    caja.append(campo(t.tuRespuesta, control));
    let guardar = null;
    if (p.motivo === "pregunta") {
      guardar = nodo("input");
      guardar.type = "checkbox";
      const l = nodo("label", null, "casilla");
      l.append(guardar, nodo("span", t.guardar));
      caja.append(l);
    }
    caja.append(botonDePendiente(t.responder, "secundario", (b) => {
      if (!control.value.trim()) return control.focus();
      mandarPendiente(b, ruta, { campo: p.campo, valor: control.value, guardar: Boolean(guardar && guardar.checked) });
    }));
  }
  return caja;
}

function tarjetaPendiente(envio) {
  const t = TEXTOS.envio.pendientes;
  const li = nodo("li", null, "tarjeta");
  const enlace = nodo("a", envio.titulo || "Oferta sin título", "titulo-oferta");
  enlace.href = `/candidaturas/${envio.candidatura_id}`;
  const h = nodo("h3");
  h.append(enlace);
  li.append(h, nodo("p", envio.empresa || "Empresa sin indicar"));
  li.append(...envio.pendientes.map((p) => unPendiente(envio, p)));
  const decidir = (accion) => (b) => mandarPendiente(b, `/api/envio/pendientes/${envio.id}/decidir`, { accion });
  const acciones = nodo("div", null, "acciones-datos");
  if (envio.pendientes.some((p) => p.motivo === "eliminatorio")) {
    acciones.append(botonDePendiente(t.igual, "", decidir("igual")));
  }
  if (envio.url) {
    acciones.append(botonDePendiente(t.yo, "secundario", decidir("yo")));
  }
  acciones.append(botonDePendiente(t.descartar, "boton-texto", decidir("descartar")));
  li.append(acciones);
  return li;
}

async function pintarPendientes() {
  const r = await api("/api/envio/pendientes");
  if (!r.ok) return avisar(r.motivo, true);
  $("pendientes").hidden = !r.datos.length;
  $("pendientes-titulo").textContent = `${TEXTOS.envio.pendientes.titulo} (${r.datos.length})`;
  $("pendientes-lista").replaceChildren(...r.datos.map(tarjetaPendiente));
}
