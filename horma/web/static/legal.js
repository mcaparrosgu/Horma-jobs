// Textos legales (RF-15.21): los datos de la responsable y la versión salen del servidor, no de la página.
(async () => {
  let d = null;
  try {
    const r = await fetch("/api/legal");
    if (r.ok) d = await r.json();
  } catch (e) { /* sin datos: se queda el aviso */ }
  for (const [grupo, clave] of [["responsable", "responsable"], ["politica", "politica"], ["condiciones", "condiciones"]]) {
    for (const el of document.querySelectorAll(`[data-${grupo}]`)) {
      const v = d && d[clave][el.dataset[grupo]];
      el.textContent = v || (grupo === "responsable" ? "(por completar antes de abrir Horma)" : "");
    }
  }
})();
