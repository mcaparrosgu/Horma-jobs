// Antes de pagar (spec 019, RF-19.5 y 19.6): qué compra, las dos casillas y «Ir al pago». Los textos y el
// importe los pone el servidor.
const TITULOS = { pase: "Pase de 30 días", paquete: "Paquete de candidaturas" };

(async () => {
  const yo = await arrancar("/cuenta");
  if (!yo) return;
  const producto = location.pathname.split("/").pop();
  const r = await api(`/api/comprar/${producto}`);
  if (!r.ok) return avisar(r.motivo, true);
  const d = r.datos;
  $("titulo").textContent = TITULOS[producto];
  document.title = `${TITULOS[producto]} · Horma`;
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
