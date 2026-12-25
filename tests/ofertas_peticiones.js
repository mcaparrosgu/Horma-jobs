// Ofertas pide cada dato una sola vez y no repite la lista sin una tanda nueva (spec 010, T82; RF-10.22 a 10.22c).
// Uso: node tests/ofertas_peticiones.js   (no necesita la API: sirve la pantalla real y simula las rutas).
const fs = require('node:fs');
const path = require('node:path');
const os = require('node:os');
const assert = require('node:assert/strict');

function playwright() {
  try { return require('playwright'); } catch {}
  const cache = path.join(process.env.LOCALAPPDATA || path.join(os.homedir(), '.npm'),
    process.env.LOCALAPPDATA ? 'npm-cache' : '', '_npx');
  for (const d of fs.existsSync(cache) ? fs.readdirSync(cache) : []) {
    const p = path.join(cache, d, 'node_modules', 'playwright');
    if (fs.existsSync(p)) return require(p);
  }
  throw new Error('Falta Playwright: ejecuta una vez «npx playwright --version»');
}

const ESTATICOS = path.join(__dirname, '..', 'horma', 'web', 'static');
const TIPOS = { '.js': 'text/javascript', '.css': 'text/css', '.html': 'text/html', '.svg': 'image/svg+xml' };
const OFERTA = { id: 1, titulo: 'Camarera', empresa: 'Bar La Marina', ubicacion: 'Valencia', nota: 80,
  sin_puntuar: false, descartada: false, condiciones: [], explicacion: 'x', fuente: 'catalogo', url: null,
  candidatura: null, propia: false, fecha_publicacion: '2026-12-01' };
// MEDIR=1 LATENCIA_MS=200: cuánto tarda la pantalla en enseñar la lista con esa espera en cada petición.
const LATENCIA_MS = Number(process.env.LATENCIA_MS || 0);
const TAREA = (progreso, estado = 'en_curso') => ({ id: 9, tipo: 'recomendar', estado, progreso, motivo: null });

async function abrir(navegador, { perfil = 200, avance = [0, 0, 50, 50, 100] } = {}) {
  const ctx = await navegador.newContext({ viewport: { width: 1280, height: 800 } });
  const n = {};
  let sondeo = 0;
  await ctx.route('**/*', async (r) => {
    const u = new URL(r.request().url());
    const ruta = u.pathname;
    n[ruta] = (n[ruta] || 0) + 1;
    if (ruta.startsWith('/api/') && LATENCIA_MS) await new Promise((f) => setTimeout(f, LATENCIA_MS));
    if (process.env.DEPURAR) console.error(ruta);
    if (ruta === '/ofertas') return r.fulfill({ contentType: 'text/html', body: fs.readFileSync(path.join(ESTATICOS, 'ofertas.html')) });
    if (ruta.startsWith('/static/')) {
      const f = path.join(ESTATICOS, ruta.slice(8));
      return fs.existsSync(f) ? r.fulfill({ contentType: TIPOS[path.extname(f)] || 'application/octet-stream', body: fs.readFileSync(f) })
        : r.fulfill({ status: 404, body: '' });
    }
    if (ruta === '/sw.js') return r.fulfill({ status: 404, body: '' });
    if (ruta === '/api/yo') return r.fulfill({ json: { csrf: 'x', admin: false, politica_pendiente: false } });
    if (ruta === '/api/perfil') {
      return perfil === 200 ? r.fulfill({ json: { perfil: { nombre: 'Ana', titular: { valor: 'camarera' } } } })
        : r.fulfill({ status: perfil, json: { detail: 'fallo' } });
    }
    if (ruta === '/api/preferencias') return r.fulfill({ json: { rango_min: 40, rango_max: 100, orden: 'compatibles', puestos: [], excluidos: [], lugares: [], origen: [], solo_remoto: false, solo_salario: false, incluir_propias: true, sueldo_minimo: null } });
    if (ruta === '/api/preferencias/opciones') return r.fulfill({ json: { total: 1, puestos: [], grupos: { familias: [], sectores: [], niveles: [], contratos: [], paises: [], idiomas: [] } } });
    if (ruta === '/api/uso') return r.fulfill({ json: { margen: null, plan: 'gratuito', puntuar_ahora: true, puntuar_sola_agotado: false } });
    if (ruta === '/api/recomendaciones') return r.fulfill({ json: { recomendaciones: [OFERTA] } });
    if (ruta === '/api/tareas/activas') return r.fulfill({ json: { tareas: u.search.includes('tipo=recomendar') && avance ? [{ id: 9 }] : [] } });
    if (ruta === '/api/tareas/9') {
      const i = Math.min(sondeo++, avance.length - 1);
      return r.fulfill({ json: TAREA(avance[i], i === avance.length - 1 ? 'hecha' : 'en_curso') });
    }
    if (ruta === '/api/ofertas/propias') return r.fulfill({ json: [] });
    if (ruta === '/api/envio') return r.fulfill({ json: { activo: false, consentido: true } });
    return r.fulfill({ json: {} });
  });
  const p = await ctx.newPage();
  p.on('pageerror', (e) => console.error('pageerror', e.stack.split('\n').slice(0,3).join(' | ')));
  p.on('console', (m) => m.type() === 'error' && console.error('console', m.text()));
  await p.goto('http://localhost/ofertas');
  return { ctx, p, n };
}

(async () => {
  const navegador = await playwright().chromium.launch({ channel: 'chrome' });
  try {
    // Con una tarea en marcha: el perfil, una vez; la lista, al abrir, con cada tanda (50 y 100) y al terminar.
    if (process.env.MEDIR) {
      const t0 = Date.now();
      const m = await abrir(navegador, { avance: null });
      await m.p.waitForFunction(() => document.querySelector('#filas')?.children.length > 0);
      console.log(`lista a la vista en ${Date.now() - t0} ms (con ${LATENCIA_MS} ms por petición)`);
      await m.ctx.close();
      return;
    }
    let { ctx, p, n } = await abrir(navegador);
    await p.waitForTimeout(500);
    assert.equal(n['/api/perfil'], 1, '/api/perfil se pide una vez');
    assert.equal(n['/api/recomendaciones'], 1, 'al abrir, la lista una vez');
    await p.waitForFunction(() => document.querySelector('#filas')?.children.length > 0);
    await p.waitForTimeout(9000);   // los sondeos del avance (0, 0, 50, 50, 100)
    assert.equal(n['/api/perfil'], 1);
    // tandas nuevas: 50 y 100 (el 0 repetido y el 50 repetido no vuelven a pedirla) + el cierre
    assert.ok(n['/api/recomendaciones'] <= 4, `la lista no se repite sin tanda: ${n['/api/recomendaciones']}`);
    // Spec 021, T05: chips, orden, buscador y el panel «Filtros» no piden nada al servidor (RF-8.4c).
    const antes = JSON.stringify(n);
    // Sin nada guardado, el panel sale abierto al entrar.
    assert.ok(await p.locator('#que-buscas').isVisible());
    await p.click('#cerrar-filtros');
    await p.click('#chips [data-estado="descartadas"]');
    await p.click('#chips [data-estado="nuevas"]');
    await p.selectOption('#orden', 'compatibles');
    await p.fill('#busqueda', 'cama');
    await p.click('#abrir-filtros');
    await p.check('#ver-publico');
    await p.click('#cerrar-filtros');
    assert.equal(await p.locator('.tarjeta-oferta').count(), 0, '«Empleo público» la esconde');
    await p.click('#filtros-puestos button');
    assert.equal(await p.locator('.tarjeta-oferta').count(), 1, '«Quitar» la devuelve');
    assert.equal(JSON.stringify(n), antes, 'ninguna petición');

    // Spec 021, T06: «Más» y «Preparar candidatura», solo con el teclado.
    const enfocado = () => p.evaluate(() => document.activeElement.textContent);
    await p.focus('.mas-acciones > summary');
    await p.keyboard.press('Enter');
    for (const esperado of ['Descartar', 'Corregir explicación', 'Envíala por mí']) {
      await p.keyboard.press('Tab');
      assert.equal(await enfocado(), esperado);
    }
    await p.keyboard.press('Shift+Tab');
    await p.keyboard.press('Enter');   // «Corregir explicación»: el formulario, con el foco dentro
    assert.equal(await p.evaluate(() => document.activeElement.type), 'number');
    await p.click('.porque-cuerpo .editor button[type="button"]');
    assert.equal(await enfocado(), 'Más');
    await p.focus('.detalle .acciones .primario-mov');
    await p.keyboard.press('Enter');   // «Sin carta» se pregunta aquí (RF-21.31); Escape no prepara nada
    assert.ok(await p.locator('.ventana-carta').isVisible());
    await p.keyboard.press('Escape');
    await p.waitForSelector('.ventana-carta', { state: 'detached' });
    assert.equal(n['/api/candidaturas'], undefined, 'sin elegir no se prepara');
    for (const nombre of ['Envíala por mí', 'Descartar']) {
      if (!(await p.locator('.mas-acciones').getAttribute('open') !== null)) await p.click('.mas-acciones > summary');
      await p.focus(`.acciones-mas button:has-text("${nombre}")`);
      await p.keyboard.press('Enter');
      await p.waitForTimeout(500);
      if (nombre === 'Envíala por mí') await p.keyboard.press('Escape');   // la pregunta de la carta
    }
    assert.ok(n['/api/envio'] >= 2 && n['/api/descartes/1'] === 1, 'las dos responden al teclado');
    await ctx.close();

    // Una petición que falla se ve como hoy: la pantalla carga, sin titular.
    ({ ctx, p, n } = await abrir(navegador, { perfil: 500, avance: null }));
    await p.waitForFunction(() => document.querySelector('#filas')?.children.length > 0);
    assert.equal(n['/api/perfil'], 1);
    assert.ok(!(await p.textContent('#entradilla')).includes('camarera'));
    await ctx.close();
    console.log('ok');
  } finally {
    await navegador.close();
  }
})().catch((e) => { console.error(e); process.exit(1); });
