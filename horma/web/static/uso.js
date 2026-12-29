// Piezas de pantalla del uso (spec 017, U): lo comparten Ofertas, Candidaturas y Perfil. Los textos, en textos.js.
let usoActual = null;   // la última respuesta de /api/uso; null mientras no llega o si falla

async function leerUso() {
  const r = await api("/api/uso");
  usoActual = r.ok ? r.datos : null;
  return usoActual;
}

// Los botones de compra que manda el servidor (spec 019, RF-19.4); con el cobro apagado, nada. Grises: el botón
// de color de la vista es el de la tarea (RF-21.6).
function botonesDeCompra(u) {
  return ((u && u.compra) || []).map((p) => {
    const a = nodo("a", p.texto, "boton secundario");
    a.href = p.url;
    return a;
  });
}

// «Tengo un código» (RF-17.24c): el botón, su formulario y lo que responde. `alCanjear` repinta la pantalla.
function formularioCodigo(alCanjear) {
  const tengo = nodo("button", USO.tengoCodigo, "secundario");
  tengo.type = "button";
  const forma = nodo("form", null, "fila fila-url");
  forma.hidden = true;
  forma.dataset.manda = "";   // abierto, su «Activar» lleva el color (RF-21.6)
  const campoCodigo = nodo("input");
  campoCodigo.type = "text";
  campoCodigo.maxLength = 40;
  campoCodigo.required = true;
  campoCodigo.autocomplete = "off";
  campoCodigo.setAttribute("aria-label", USO.codigo);
  campoCodigo.placeholder = USO.codigo;
  const activar = nodo("button", USO.activar, "primario-mov");
  activar.type = "submit";
  forma.append(campoCodigo, activar);
  const estado = nodo("p", "", "suave");
  estado.setAttribute("role", "status");
  tengo.addEventListener("click", () => {
    forma.hidden = false;
    campoCodigo.focus();
  });
  forma.addEventListener("submit", async (e) => {
    e.preventDefault();
    activar.disabled = true;
    const r = await api("/api/pase/codigo", { metodo: "POST", cuerpo: { codigo: campoCodigo.value } });
    activar.disabled = false;
    estado.className = r.ok ? "suave" : "alerta";
    estado.textContent = r.ok ? r.datos.mensaje : r.motivo;
    if (r.ok) {
      forma.hidden = true;
      await alCanjear(r.datos.mensaje);
    }
  });
  return { tengo, forma, estado };
}

// «Ver un ejemplo» y «Tengo un código» (RF-17.16b y 17.24c). En Candidaturas, el ejemplo solo sin ninguna (RF-21.43).
function accionesGratuito(alCanjear, { ejemplo = true, compra = true } = {}) {
  const caja = nodo("div", null, "acciones-ahora");
  const botones = nodo("div", null, "acciones-datos");
  const { tengo, forma, estado } = formularioCodigo(alCanjear);
  if (compra) botones.append(...botonesDeCompra(usoActual));   // los primeros (RF-19.4)
  if (ejemplo) {
    const ver = nodo("a", USO.verEjemplo, "boton secundario");
    ver.href = "/candidaturas/ejemplo?ejemplo";
    botones.append(ver);
  }
  botones.append(tengo);
  caja.addEventListener("click", (e) => e.stopPropagation());   // dentro de una fila que se despliega
  caja.append(botones, forma, estado);
  return caja;
}

// Una candidatura en espera o guardada (RF-17.20 y 17.21): su texto y sus botones. `alCambiar` repinta.
function bloqueEnEspera(c, alCambiar) {
  const guardada = c.espera === "guardada";
  const mes = usoActual && usoActual.plan === "gratuito" && usoActual.aviso === "periodo" ? mesDe(usoActual.vuelve) : null;
  const caja = nodo("div", null, "acciones-ahora");
  caja.append(nodo("p", !guardada ? USO.enEspera : mes ? USO.guardadaMes(mes) : USO.guardada, "suave"));
  const botones = nodo("div", null, "acciones-datos");
  const accion = (texto, clase, llamada) => {
    const b = nodo("button", texto, clase);
    b.type = "button";
    b.addEventListener("click", async () => {
      b.disabled = true;
      const r = await llamada();
      if (!r.ok) {
        b.disabled = false;
        avisar(r.motivo, true);
      }
      await alCambiar();
    });
    botones.append(b);
  };
  // «Preparar» solo cuando vuelve a tener candidaturas y margen.
  if (guardada && usoActual && usoActual.guardadas) {
    accion(USO.preparar, "primario-mov", () => api(`/api/candidaturas/${c.id}/preparar`, { metodo: "POST" }));
  }
  accion(guardada ? USO.quitar : USO.quitarEspera, "secundario",
    () => api(`/api/candidaturas/${c.id}`, { metodo: "DELETE" }));
  caja.append(botones);
  return caja;
}
