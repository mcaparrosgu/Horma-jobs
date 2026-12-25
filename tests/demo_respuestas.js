// Lo único que la demo pública añade a las pantallas de Horma (spec 021, RF-21.66 y 21.67): contesta con lo
// grabado (`grabado.js`, que se carga antes), no guarda nada y lleva siempre a la vista «Demo con datos inventados».
(() => {
  const grabado = window.DEMO_GRABADO;
  const nativo = window.fetch.bind(window);
  const NADA = 'En la demo no se guarda nada.';
  // Salen solas al abrir una pantalla: se contestan sin decir nada.
  const CALLADAS = { 'POST /api/recomendar': { motivo: 'sin_pendientes', tarea_id: null } };
  // S24: dónde ver el resultado ya hecho.
  const MENSAJES = { '/api/candidaturas': `${NADA} Mira una candidatura ya preparada en «Candidaturas».` };
  const responder = (status, cuerpo) => new Response(JSON.stringify(cuerpo),
    { status, headers: { 'Content-Type': 'application/json' } });
  let avisar = () => {};

  window.fetch = async (recurso, opciones = {}) => {
    const url = new URL(recurso, location.href);
    const metodo = (opciones.method || 'GET').toUpperCase();
    if (url.origin === location.origin && url.pathname.startsWith('/static/')) return nativo(recurso, opciones);
    if (metodo !== 'GET') {
      const callada = CALLADAS[`${metodo} ${url.pathname}`];
      if (callada) return responder(200, callada);
      const detail = MENSAJES[url.pathname] || NADA;
      avisar(detail);
      return responder(403, { detail });
    }
    const ruta = url.pathname + url.search;
    const hecha = grabado.respuestas[`GET ${ruta}`];
    if (hecha) return responder(hecha.status, hecha.body);
    console.error(`DEMO sin grabar: ${ruta}`);
    return responder(404, { detail: NADA });
  };

  if (!window.document) return;   // los tests, sin navegador

  if (navigator.serviceWorker) navigator.serviceWorker.register = () => Promise.resolve();

  const SIN_BLOQUEAR = ['checkbox', 'radio', 'range', 'button', 'submit', 'reset', 'hidden'];
  const nodo = (id, texto, estilo) => {
    const el = document.createElement('div');
    el.className = id;
    el.textContent = texto;
    el.style.cssText = `position:fixed;left:50%;transform:translateX(-50%);z-index:100;width:max-content;
      max-width:92vw;text-align:center;font:600 13px/1.4 var(--f-body,sans-serif);color:var(--ink,#000);
      background:var(--surface,#fff);border:2px solid var(--accent,#000);border-radius:999px;padding:3px 12px;${estilo}`;
    return el;
  };
  // Una franja fija arriba, con su hueco reservado en la página: siempre a la vista y sin tapar botones.
  const marca = () => nodo('demo-marca', 'Demo con datos inventados', `pointer-events:none;top:0;left:0;right:0;
    transform:none;width:auto;max-width:none;height:24px;border-width:0 0 2px;border-radius:0;padding:1px 8px;
    box-sizing:border-box`);
  let quitar = 0;

  // Una ventana abierta tapa la página: el aviso va dentro de ella.
  const encima = () => [...document.querySelectorAll('dialog[open]')].pop() || document.body;

  avisar = (texto) => {
    document.querySelectorAll('.demo-mensaje').forEach((x) => x.remove());
    const el = nodo('demo-mensaje', texto, 'bottom:96px;border-radius:12px;padding:10px 16px');
    el.setAttribute('role', 'status');
    encima().append(el);
    clearTimeout(quitar);
    quitar = setTimeout(() => el.remove(), 6000);
  };

  function repasar() {
    document.body.style.paddingTop = '24px';
    for (const c of document.querySelectorAll('input, textarea')) {
      if (!SIN_BLOQUEAR.includes(c.type) && !c.disabled) c.disabled = true;
    }
    for (const c of document.querySelectorAll('[contenteditable="true"]')) c.contentEditable = 'false';
    for (const donde of [document.body, ...document.querySelectorAll('dialog[open]')]) {
      if (![...donde.children].some((x) => x.className === 'demo-marca')) donde.append(marca());
    }
  }

  // Los enlaces que la demo no tiene (legales, descargas, ofertas de fuera) no se siguen.
  document.addEventListener('click', (e) => {
    const a = e.target.closest?.('a[href]');
    if (!a || a.getAttribute('href').startsWith('#')) return;
    const url = new URL(a.href, location.href);
    if (url.origin === location.origin && grabado.paginas.includes(url.pathname)) return;
    e.preventDefault();
    avisar(url.origin !== location.origin ? 'En la demo no se abren enlaces a otras webs.'
      : url.pathname.startsWith('/api/') ? 'En la demo no se descargan archivos.'
        : 'En la demo no está esta página.');
  }, true);

  document.addEventListener('DOMContentLoaded', () => {
    repasar();
    new MutationObserver(repasar).observe(document.body,
      { subtree: true, childList: true, attributes: true, attributeFilter: ['disabled', 'open'] });
  });
})();
