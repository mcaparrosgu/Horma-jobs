// RF-15.22: con una versión nueva de la política, la usuaria la ve (y lo que cambia) antes de seguir.
const $ = (id) => document.getElementById(id);
let csrf = "";

(async () => {
  const yo = await fetch("/api/yo");
  if (!yo.ok) { location.href = "/"; return; }
  const sesion = await yo.json();
  csrf = sesion.csrf;
  if (!sesion.politica_pendiente) { location.href = "/"; return; }
  const d = await (await fetch("/api/legal")).json();
  $("cambios").textContent = `Versión ${d.politica.version}: ${d.politica.cambios}`;
})();

$("vista").addEventListener("click", async () => {
  const r = await fetch("/api/cuenta/politica/vista", { method: "POST", headers: { "X-CSRF-Token": csrf } });
  if (r.ok) location.href = "/";
  else $("aviso").textContent = "No se pudo guardar. Inténtalo de nuevo.";
});
