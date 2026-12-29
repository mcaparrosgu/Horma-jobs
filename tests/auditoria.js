// Auditoría de accesibilidad propia (spec 006, T17; spec 020, T20), sin axe: contraste del texto (WCAG 1.4.3), nombre de
// cada control (4.1.2), tamaño de los controles (44 px, RF-6.7) y foco con teclado (2.4.7 y 2.4.11).
// Se usa desde `tests/capturas.js` con `AUDITORIA=1`: en lugar de la imagen, escribe lo que falla.
const auditar = async (p) => {
  const fallos = await p.evaluate(() => {
    const out = [];
    const visible = (el) => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el);
      return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none' && !el.closest('[hidden]'); };
    // `oklch()` y `color()` llegan tal cual del estilo calculado: se pintan en un lienzo para leer su color real.
    const lienzo = Object.assign(document.createElement('canvas'), { width: 1, height: 1 }).getContext('2d', { willReadFrequently: true });
    const pintado = (c) => { lienzo.clearRect(0, 0, 1, 1); lienzo.fillStyle = c; lienzo.fillRect(0, 0, 1, 1);
      const [r, g, b, a] = lienzo.getImageData(0, 0, 1, 1).data; return [r, g, b, a / 255]; };
    const rgba = (c) => { const m = c.match(/^rgba?\(([^)]+)\)/); if (!m) return pintado(c);
      const v = m[1].split(/[ ,/]+/).filter(Boolean).map(Number); return [v[0], v[1], v[2], v[3] === undefined ? 1 : v[3]]; };
    const mezcla = (f, b) => [0, 1, 2].map((i) => f[i] * f[3] + b[i] * (1 - f[3])).concat([1]);
    const lum = (c) => { const [r, g, b] = c.slice(0, 3).map((x) => { x /= 255; return x <= 0.03928 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4; });
      return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
    const ratio = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((m, n) => n - m); return (x + 0.05) / (y + 0.05); };
    // Una banda pintada detrás con `::before` (portada, D-433) cuenta como fondo de lo que lleva encima.
    const fondo = (el) => { let capas = []; for (let e = el; e; e = e.parentElement) { const banda = getComputedStyle(e, '::before');
        const c = rgba((banda.position === 'absolute' && banda.zIndex === '-1' ? banda : getComputedStyle(e)).backgroundColor);
        if (c[3] > 0) { capas.push(c); if (c[3] === 1) break; } }
      let base = [255, 255, 255, 1]; if (getComputedStyle(document.documentElement).colorScheme.includes('dark') && !capas.length) base = [10, 10, 10, 1];
      return capas.reverse().reduce((acc, c) => mezcla(c, acc), base); };
    const nombre = (el) => {
      const por = (id) => (document.getElementById(id) || {}).textContent;
      let n = el.getAttribute('aria-label') || (el.getAttribute('aria-labelledby') || '').split(' ').map(por).join(' ');
      if (!n && el.labels && el.labels.length) n = [...el.labels].map((l) => l.textContent).join(' ');
      if (!n && el.tagName === 'INPUT' && ['submit', 'button'].includes(el.type)) n = el.value;
      if (!n) n = el.textContent || el.getAttribute('title') || el.getAttribute('placeholder') || '';
      return n.trim();
    };
    const etiqueta = (el) => `${el.tagName.toLowerCase()}${el.id ? '#' + el.id : ''}${el.className && typeof el.className === 'string' ? '.' + el.className.trim().split(/\s+/)[0] : ''} «${(el.textContent || '').trim().slice(0, 30)}»`;
    // 1. Contraste del texto
    const vistos = new Set();
    for (const el of document.querySelectorAll('body *')) {
      if (!visible(el) || el.disabled || ['SCRIPT', 'STYLE', 'OPTION'].includes(el.tagName)) continue;
      const propio = [...el.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim());
      if (!propio) continue;
      const s = getComputedStyle(el);
      const fondoEl = fondo(el); const col = mezcla(rgba(s.color), fondoEl);
      const grande = parseFloat(s.fontSize) >= 24 || (parseFloat(s.fontSize) >= 18.66 && Number(s.fontWeight) >= 700);
      const r = ratio(col, fondoEl); const min = grande ? 3 : 4.5;
      if (r < min && !vistos.has(etiqueta(el))) { vistos.add(etiqueta(el)); out.push(`contraste ${r.toFixed(2)} < ${min}: ${etiqueta(el)}`); }
    }
    // Un botón de color a la vez (RF-21.6). Con una ventana abierta, solo cuentan los suyos; pestañas, chips y lo marcado
    // usan el acento para decir qué está elegido, no son botones de acción.
    const sonda = Object.assign(document.createElement('i'), { hidden: true });
    sonda.style.background = 'var(--accent)';
    document.body.append(sonda);
    const acento = getComputedStyle(sonda).backgroundColor;
    sonda.remove();
    // Fuera: Admin (solo recibe los tokens, RF-21.8) y la portada, con «Continuar con Google» arriba y abajo.
    const fuera = document.querySelector('.cabecera-admin, .cabecera-portada');
    const deColor = fuera ? [] : [...(document.querySelector('dialog:modal') || document).querySelectorAll('button, .boton')].filter((el) => visible(el)
      && !el.matches('.pestana, .chip, [role=tab], [aria-pressed], [aria-current]') && getComputedStyle(el).backgroundColor === acento);
    if (deColor.length > 1) out.push(`${deColor.length} botones de color a la vez: ${deColor.map(etiqueta).join(', ')}`);
    // 2. Nombre y tamaño de los controles
    const controles = [...document.querySelectorAll('a[href], button, input:not([type=hidden]), select, textarea, summary, [role=button], [role=tab]')].filter(visible);
    for (const el of controles) {
      if (!nombre(el)) out.push(`sin nombre: ${etiqueta(el)}`);
      const r = el.getBoundingClientRect();
      const enTexto = el.tagName === 'A' && !el.classList.contains('boton') && !el.classList.contains('pestana') && getComputedStyle(el).display === 'inline';
      const casilla = el.type === 'checkbox' || el.type === 'radio';
      const soloLector = el.classList.contains('solo-lector');   // el campo de archivo oculto: su botón es la etiqueta
      if (!soloLector && !enTexto && !casilla && r.height < 43.5) out.push(`alto ${Math.round(r.height)} px < 44: ${etiqueta(el)}`);
      if (casilla && !(el.closest('label') && el.closest('label').getBoundingClientRect().height >= 43.5)) out.push(`casilla sin zona de 44 px: ${etiqueta(el)}`);
    }
    return out;
  });
  // 3. Foco con teclado: cada control, al recibirlo, se ve y no queda bajo la cabecera fija.
  await p.keyboard.press('Shift');   // modo teclado: el foco puesto desde el código enseña `:focus-visible`
  const foco = await p.evaluate(async () => {
    const out = []; const sel = 'a[href], button, input:not([type=hidden]), select, textarea, summary';
    // Con una ventana modal abierta, lo de fuera no puede recibir el foco (y la ventana va por encima de la cabecera).
    const modal = document.querySelector('dialog:modal');
    const lista = [...(modal || document).querySelectorAll(sel)].filter((el) => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el);
      return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && !el.disabled && !el.closest('[hidden]') && !el.closest('details:not([open]) > :not(summary)'); });
    // Solo la cabecera de arriba tapa por arriba: el menú lateral ocupa casi todo el alto y va al lado (RF-21.11).
    const cab = document.querySelector('.cabecera'); const fija = cab && getComputedStyle(cab).position !== 'static';
    const alto = fija && cab.getBoundingClientRect().height < 200 ? cab.getBoundingClientRect().height : 0;
    const barra = document.querySelector('.con-menu nav');   // en el móvil, el menú flota abajo (RF-21.13)
    for (const el of lista.slice(0, 80)) {
      el.focus({ preventScroll: false });
      await new Promise((r) => setTimeout(r, 0));
      if (document.activeElement !== el) { out.push(`no recibe el foco: ${el.tagName.toLowerCase()}#${el.id} «${(el.textContent || '').trim().slice(0, 25)}»`); continue; }
      const s = getComputedStyle(el);
      // En los rangos el contorno va en el tirador (`::-webkit-slider-thumb`): se comprueba aparte, comparando la imagen.
      const visible = el.type === 'range' || (s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) > 0) || (s.boxShadow && s.boxShadow !== 'none');
      if (!visible) out.push(`foco invisible: ${el.tagName.toLowerCase()}${el.id ? '#' + el.id : ''} «${(el.textContent || '').trim().slice(0, 25)}»`);
      if (alto && !modal && !el.closest('.cabecera') && el.getBoundingClientRect().top < alto - 1) out.push(`foco bajo la cabecera: ${el.tagName.toLowerCase()}${el.id ? '#' + el.id : ''}`);
      const abajo = barra && getComputedStyle(barra).position === 'fixed' && getComputedStyle(barra).display !== 'none' && barra.getBoundingClientRect();
      if (abajo && abajo.width > abajo.height && !modal && !el.closest('.cabecera') && el.getBoundingClientRect().bottom > abajo.top + 1) out.push(`foco bajo el menú: ${el.tagName.toLowerCase()}${el.id ? '#' + el.id : ''}`);
    }
    return out;
  });
  // Foco de los rangos: la imagen del control con foco tiene que ser distinta de la de sin foco.
  const modal = await p.locator('dialog:modal').count();
  for (const rango of await p.locator(`${modal ? 'dialog:modal ' : ''}input[type=range]:visible`).all()) {
    await rango.evaluate((el) => el.blur());
    const sin = await rango.screenshot();
    await rango.focus();
    if (sin.equals(await rango.screenshot())) foco.push(`foco invisible: input#${await rango.getAttribute('id')}`);
    await rango.evaluate((el) => el.blur());
  }
  return [...fallos, ...foco];
};
module.exports = { auditar };
