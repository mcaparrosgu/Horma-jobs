// Tema claro/oscuro (RF-6.1d). Se carga en <head>, sin defer, para aplicar el tema guardado antes de pintar.
// Si el navegador no deja guardar (modo privado, datos bloqueados), la página sigue el tema del sistema.
(function () {
  const CLAVE = "horma-tema";
  const raiz = document.documentElement;

  function leer() {
    try {
      const v = localStorage.getItem(CLAVE);
      return v === "dark" || v === "light" ? v : null;
    } catch (e) {
      return null;
    }
  }

  function guardar(valor) {
    try {
      localStorage.setItem(CLAVE, valor);
    } catch (e) {
      /* sin almacenamiento: el cambio vale solo para esta visita */
    }
  }

  function esOscuro() {
    const puesto = raiz.getAttribute("data-theme");
    if (puesto) return puesto === "dark";
    return !!(window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches);
  }

  function pintarBotones() {
    for (const b of document.querySelectorAll("[data-tema-boton]")) pintarBoton(b);
  }

  const SOL = ["M12 16a4 4 0 1 0 0-8 4 4 0 0 0 0 8z", "M12 2v2", "M12 20v2", "M4.9 4.9l1.4 1.4",
               "M17.7 17.7l1.4 1.4", "M2 12h2", "M20 12h2", "M4.9 19.1l1.4-1.4", "M17.7 6.3l1.4-1.4"];
  const LUNA = ["M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"];

  function dibujo(trazos) {
    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns, "svg");
    for (const [k, v] of Object.entries({ viewBox: "0 0 24 24", width: "22", height: "22", fill: "none",
      stroke: "currentColor", "stroke-width": "2", "stroke-linecap": "round", "stroke-linejoin": "round",
      "aria-hidden": "true" })) svg.setAttribute(k, v);
    for (const d of trazos) {
      const p = document.createElementNS(ns, "path");
      p.setAttribute("d", d);
      svg.append(p);
    }
    return svg;
  }

  // Un sol o una luna, con el nombre del tema al que cambia (RF-21.14).
  function pintarBoton(b) {
    const nombre = esOscuro() ? "Cambiar a tema claro" : "Cambiar a tema oscuro";
    b.classList.add("boton-icono");
    b.replaceChildren(dibujo(esOscuro() ? SOL : LUNA));
    b.setAttribute("aria-label", nombre);
    b.title = nombre;
  }

  function alternarTema() {
    const nuevo = esOscuro() ? "light" : "dark";
    raiz.setAttribute("data-theme", nuevo);
    guardar(nuevo);
    pintarBotones();
  }

  // Une un botón al tema.
  function vincularTema(boton) {
    if (!boton || boton.hasAttribute("data-tema-boton")) return;
    boton.setAttribute("data-tema-boton", "");
    boton.addEventListener("click", alternarTema);
    pintarBoton(boton);
  }

  const guardado = leer();
  if (guardado) raiz.setAttribute("data-theme", guardado);
  window.alternarTema = alternarTema;
  window.vincularTema = vincularTema;
  document.addEventListener("DOMContentLoaded", () => vincularTema(document.getElementById("tema")));
})();
