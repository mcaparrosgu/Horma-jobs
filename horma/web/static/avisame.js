// «Avísame cuando se pueda comprar» (RF-21.48 a 21.50). Apagado, `GET /api/avisame` da 404 y no salen los botones.
(async () => {
  const el = (id) => document.getElementById(id);
  const POLITICA = "política de privacidad";
  const PLANES = ["pase", "paquete"];
  const contados = new Set();   // un clic por plan y carga de página (RF-21.49)
  let plan = "";

  const decir = (texto, error) => {
    const m = el("avisame-mensaje");
    m.textContent = texto;
    m.className = error ? "aviso error" : "aviso";
    m.focus();
  };
  const enviar = (ruta, cuerpo) => fetch(ruta, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(cuerpo) });

  let consentimiento;
  try {
    const r = await fetch("/api/avisame");
    if (!r.ok) return;
    consentimiento = (await r.json()).texto;
  } catch (e) { return; }

  // El texto de la casilla es el del servidor (el de la versión que se guarda), con la política enlazada.
  const [antes, despues] = consentimiento.split(POLITICA);
  const enlace = document.createElement("a");
  enlace.href = "/privacidad";
  enlace.textContent = POLITICA;
  el("avisame-texto").replaceChildren(document.createTextNode(antes), enlace, document.createTextNode(despues));

  for (const p of PLANES) {
    el(`avisame-${p}`).hidden = false;
    el(`avisame-${p}`).addEventListener("click", () => {
      plan = p;
      if (!contados.has(p)) {
        contados.add(p);
        enviar("/api/avisame/clic", { plan: p }).catch(() => {});
      }
      el("avisame-form").hidden = false;
      el("avisame-mensaje").textContent = "";
      el("avisame-correo").focus();
    });
  }

  el("avisame-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const correo = el("avisame-correo").value.trim();
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(correo)) return decir("Ese correo no parece válido.", true);
    if (!el("avisame-casilla").checked) return decir("Marca la casilla para que podamos escribirte.", true);
    try {
      const r = await enviar("/api/avisame", { correo, plan, consentimiento: true });
      const d = await r.json();
      if (r.ok) return decir(d.mensaje);
      decir(typeof d.detail === "string" ? d.detail : "No se ha podido enviar. Inténtalo de nuevo.", true);
    } catch (err) {
      decir("No se ha podido enviar. Inténtalo de nuevo.", true);
    }
  });
})();
