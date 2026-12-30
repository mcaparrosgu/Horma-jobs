// Desistir del contrato (spec 019, RF-19.15 y 19.16): la compra, lo usado, lo que se devuelve y lo que pasa. Los
// textos y la cuenta los pone el servidor. Sin pedir un motivo.
(async () => {
  const yo = await arrancar("/cuenta");
  if (!yo) return;
  const ref = location.pathname.split("/").pop();
  const ruta = `/api/compras/${encodeURIComponent(ref)}/desistir`;
  const r = await api(ruta);
  if (!r.ok) return avisar(r.motivo, true);
  $("que").textContent = r.datos.texto;
  $("desistir").hidden = false;
  $("confirmar").addEventListener("click", async () => {
    $("confirmar").disabled = true;
    const q = await api(ruta, { metodo: "POST" });
    if (!q.ok) { $("confirmar").disabled = false; return avisar(q.motivo, true); }
    $("hecho-texto").textContent = q.datos.mensaje;
    $("desistir").hidden = true;
    $("hecho").hidden = false;
  });
})();
