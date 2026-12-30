// Antes de pagar (spec 019, RF-19.5 y 19.6): qué compra, las dos casillas y «Ir al pago». Los textos y el
// importe los pone el servidor. En `/comprar/hecho`, la vuelta de Stripe (RF-19.8): lo que ha pasado con el
// pago, preguntando cada 3 s mientras se confirma.
async function vuelta(intentos) {
  const q = new URLSearchParams(location.search);
  const cancelada = q.has("cancelada") ? "?cancelada=true" : "";
  const r = await api(`/api/compras/${encodeURIComponent(q.get("compra"))}${cancelada}`);
  if (!r.ok) return avisar(r.motivo, true);
  const d = r.datos;
  if (d.estado === "desistida") return location.replace("/cuenta");
  $("resultado-texto").textContent = d.mensaje;
  $("seguir").hidden = d.estado !== "pagada";
  $("volver-sin-pago").hidden = d.estado !== "no_cobrado";
  $("resultado").hidden = false;
  if (d.estado === "confirmando" && intentos > 1) setTimeout(() => vuelta(intentos - 1), 3000);
}

(async () => {
  const yo = await arrancar("/cuenta");
  if (!yo) return;
  const producto = location.pathname.split("/").pop();
  if (producto === "hecho") {
    $("titulo").textContent = document.title = "Tu compra";
    return vuelta(20);
  }
  const r = await api(`/api/comprar/${producto}`);
  if (!r.ok) return avisar(r.motivo, true);
  const d = r.datos;
  $("que").textContent = d.texto;
  $("empieza").textContent = d.empieza || "";
  $("empieza").hidden = !d.empieza;
  $("texto-1").textContent = d.casillas[0];
  $("texto-2").textContent = d.casillas[1];
  $("compra").hidden = false;

  const casillas = [$("empezar-ya"), $("sabe")];
  const revisar = () => {
    const faltan = !casillas.every((c) => c.checked);
    $("pagar").disabled = faltan;
    $("falta").hidden = !faltan;
  };
  casillas.forEach((c) => c.addEventListener("change", revisar));
  revisar();   // el navegador puede recordar las casillas al volver atrás
  $("pagar").addEventListener("click", async () => {
    $("pagar").disabled = true;
    const q = await api("/api/compras", { metodo: "POST",
      cuerpo: { producto, empezar_ya: casillas[0].checked, sabe_lo_que_pierde: casillas[1].checked } });
    if (q.ok) { location.href = q.datos.url; return; }
    revisar();
    avisar(q.motivo, true);
  });
  $("volver").addEventListener("click", (e) => {
    if (history.length > 1) { e.preventDefault(); history.back(); }
  });
})();
