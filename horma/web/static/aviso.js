// Los enlaces de los correos de «Avísame» (RF-21.52 y 21.53). Abrirlos no hace nada: hay que pulsar. La ficha va
// tras «#», así que no llega al servidor al abrir ni queda en sus registros.
(async () => {
  const el = (id) => document.getElementById(id);
  const NO_VALE = "Este enlace ya no vale.";
  const [, uso, token] = location.hash.match(/^#(confirmar|borrar)=([\w=-]+)$/) || [];
  const decir = (texto, error) => {
    const m = el("mensaje");
    m.textContent = texto;
    m.className = error ? "aviso error" : "aviso";
    m.focus();
  };
  if (!uso) return decir(NO_VALE, true);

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
