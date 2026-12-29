// Los enlaces de los correos de «Avísame» (RF-21.52 y 21.53). Abrirlos no hace nada: hay que pulsar. La ficha va
// tras «#», así que no llega al servidor al abrir ni queda en sus registros.
// El de «Darme de baja» del correo de ofertas (RF-15.33) y el de «No quiero estos avisos» del de fin de pase
// (RF-19.12) dan de baja al abrirlo: es un solo toque.
(async () => {
  const el = (id) => document.getElementById(id);
  const NO_VALE = "Este enlace ya no vale.";
  const DE_UN_TOQUE = {
    ofertas: ["Correo con tus ofertas", "/api/correo-ofertas/baja"],
    "fin-pase": ["Aviso de fin de pase", "/api/avisos/fin-pase/baja"],
  };
  const [, uso, token] = location.hash.match(/^#(confirmar|borrar|ofertas|fin-pase)=([\w=-]+)$/) || [];
  const decir = (texto, error, enfocar = true) => {
    const m = el("mensaje");
    m.textContent = texto;
    m.className = error ? "aviso error" : "aviso";
    if (enfocar) m.focus();   // sin pulsar nada no se mueve el foco: el aviso ya se lee (role="status")
  };
  if (!uso) return decir(NO_VALE, true);

  if (DE_UN_TOQUE[uso]) {
    const [titulo, ruta] = DE_UN_TOQUE[uso];
    el("titulo").textContent = titulo;
    document.title = `${titulo} · Horma`;
    try {
      const r = await fetch(`${ruta}?t=${token}`, { method: "POST" });
      const d = await r.json();
      return r.ok ? decir(d.mensaje, false, false)
        : decir(typeof d.detail === "string" ? d.detail : NO_VALE, true, false);
    } catch (e) {
      return decir("No se ha podido hacer. Vuelve a abrir el enlace.", true, false);
    }
  }

  el(uso).hidden = false;
  el(uso).addEventListener("click", async () => {
    try {
      const r = await fetch(`/api/avisame/${uso === "borrar" ? "baja" : "confirmar"}`, {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ token }) });
      const d = await r.json();
      if (r.ok) {
        el(uso).hidden = true;
        return decir(d.mensaje);
      }
      // 404: «Avísame» apagado; 422: ficha que no lo es. Las dos, un enlace que no vale.
      decir(r.status === 404 || typeof d.detail !== "string" ? NO_VALE : d.detail, true);
    } catch (e) {
      decir("No se ha podido hacer. Inténtalo de nuevo.", true);
    }
  });
})();
