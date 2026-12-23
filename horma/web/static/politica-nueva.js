// RF-15.22 y RF-19.22: con una versión nueva de la política o de las condiciones, el usuario la ve (y lo que
// cambia) antes de seguir.
const $ = (id) => document.getElementById(id);
let csrf = "";

(async () => {
  const yo = await fetch("/api/yo");
  if (!yo.ok) { location.href = "/"; return; }
  const sesion = await yo.json();
  csrf = sesion.csrf;
  if (!sesion.politica_pendiente && !sesion.condiciones_pendientes) { location.href = "/"; return; }
  const d = await (await fetch("/api/legal")).json();
  const nombres = [];
  for (const [clave, pendiente, nombre] of [
    ["condiciones", sesion.condiciones_pendientes, "las condiciones de uso"],
    ["politica", sesion.politica_pendiente, "la política de privacidad"],
  ]) {
    if (!pendiente) continue;
    nombres.push(nombre);
    $(`cambios-${clave}`).textContent = `Versión ${d[clave].version}: ${d[clave].cambios}`;
    $(`bloque-${clave}`).hidden = false;
  }
  // «las condiciones» es plural; la política sola, singular.
  $("titulo").textContent = `${sesion.condiciones_pendientes ? "Han" : "Ha"} cambiado ${nombres.join(" y ")}`;
  document.title = `${$("titulo").textContent} · Horma`;
})();

$("vista").addEventListener("click", async () => {
  const r = await fetch("/api/cuenta/politica/vista", { method: "POST", headers: { "X-CSRF-Token": csrf } });
  if (r.ok) location.href = "/";
  else $("aviso").textContent = "No se pudo guardar. Inténtalo de nuevo.";
});
