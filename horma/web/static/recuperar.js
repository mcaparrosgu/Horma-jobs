// Cuenta en baja (RF-15.10): ve cuándo se borra; puede recuperarla o seguir con el borrado.
const $ = (id) => document.getElementById(id);
let csrf = "";

function fechaLarga(iso) {
  return new Date(`${iso}T12:00:00`).toLocaleDateString("es-ES", { day: "numeric", month: "long", year: "numeric" });
}

async function cargar() {
  const r = await fetch("/api/cuenta/baja");
  if (!r.ok) { location.href = "/"; return; }
  const d = await r.json();
  csrf = d.csrf;
  if (!d.cerrada || !d.se_borra_el) { location.href = "/"; return; }
  $("fecha").textContent = `Tu cuenta se borrará el ${fechaLarga(d.se_borra_el)}.`;
}

$("recuperar").addEventListener("click", async () => {
  const r = await fetch("/api/cuenta/recuperar", { method: "POST", headers: { "X-CSRF-Token": csrf } });
  if (r.ok) location.href = "/";
  else $("aviso").textContent = "No se pudo recuperar la cuenta. Inténtalo de nuevo.";
});

$("seguir").addEventListener("click", async () => {
  await fetch("/auth/logout", { method: "POST", headers: { "X-CSRF-Token": csrf } });
  location.href = "/";
});

cargar();
