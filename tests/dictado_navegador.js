// «Respuesta con dictado» en un navegador, con SpeechRecognition simulado (spec 016, T06; RF-16.20 a 16.24).
// Uso: node tests/dictado_navegador.js   (no necesita la API: sirve una página mínima y simula las rutas).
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
const leer = (f) => fs.readFileSync(path.join(ESTATICOS, f), 'utf8');
const PAGINA = '<!doctype html><html lang="es"><body><main id="m"></main></body></html>';

// El reconocimiento simulado: `available` y `install` configurables; `start` deja el objeto en `window.__reco`.
const SIMULADO = (disponible) => `
  window.__instalaciones = 0;
  window.SpeechRecognition = class {
    static async available() { return ${JSON.stringify(disponible)}; }
    static async install() { window.__instalaciones++; }
    start() { window.__reco = this; window.__empezo = (window.__empezo || 0) + 1; }
    stop() { window.__paro = (window.__paro || 0) + 1; }
  };`;

async function escenario(navegador, { reco, consentimiento }) {
  const ctx = await navegador.newContext({ viewport: { width: 390, height: 844 } });
  const peticiones = [];
  let vigente = consentimiento;
  await ctx.route('**/*', async (r) => {
    const u = new URL(r.request().url());
    peticiones.push(`${r.request().method()} ${u.pathname}`);
    if (u.pathname === '/') return r.fulfill({ contentType: 'text/html', body: PAGINA });
    if (u.pathname === '/api/cuenta/consentimientos' && r.request().method() === 'GET') {
      return r.fulfill({ json: vigente ? [{ id: 1, tipo: 'dictado_nube', version: 'v', dado_en: 'x' }] : [] });
    }
    if (u.pathname === '/api/cuenta/consentimientos') { vigente = true; return r.fulfill({ status: 204 }); }
    return r.abort();
  });
  const p = await ctx.newPage();
  if (reco === null) await p.addInitScript('delete window.SpeechRecognition; delete window.webkitSpeechRecognition;');
  else await p.addInitScript(SIMULADO(reco));
  await p.goto('http://localhost/');
  await p.addScriptTag({ content: leer('comun.js') + '\n' + leer('dictado.js') });
  await p.evaluate(() => {
    window.__r = respuestaConDictado({ etiqueta: 'Tu respuesta' });
    document.getElementById('m').append(window.__r.caja);
  });
  await p.waitForTimeout(400);
  return { ctx, p, peticiones };
}

(async () => {
  const { chromium } = playwright();
  const navegador = await chromium.launch({ channel: 'chrome' });
  try {
    // Sin reconocimiento de voz: ni botón ni nada pedido; sale la ayuda del teclado.
    let { ctx, p, peticiones } = await escenario(navegador, { reco: null });
    assert.equal(await p.locator('button[aria-label="Dictar"]').isVisible(), false);
    assert.match(await p.locator('.dictado').innerText(), /micrófono de tu teclado/);
    await ctx.close();

    // En el dispositivo: no pide nada (ni consentimiento) y lo dice al dictar, encima de la caja (RF-21.38).
    ({ ctx, p, peticiones } = await escenario(navegador, { reco: 'available' }));
    assert.doesNotMatch(await p.locator('.dictado').innerText(), /no sale de él/);
    assert.equal(await p.locator('button[aria-label="Dictar"]').isVisible(), true);
    assert.ok(!peticiones.some((x) => x.startsWith('POST')), peticiones.join());
    // Dictar: se ve el texto y se puede corregir; el estado se dice con texto.
    await p.locator('button[aria-label="Dictar"]').click();
    assert.match(await p.locator('.dictado').innerText(), /Escuchando…/);
    assert.match(await p.locator('.dictado > :first-child').innerText(), /no sale de él/);
    await p.evaluate(() => window.__reco.onresult({ results: [[{ transcript: 'Atendía mesas' }]] }));
    assert.equal(await p.locator('textarea').inputValue(), 'Atendía mesas');
    await p.locator('textarea').fill('Atendía mesas y cajas');
    assert.equal(await p.evaluate(() => window.__r.campo.value), 'Atendía mesas y cajas');
    // El tope: el dictado se para y avisa.
    await p.evaluate(() => window.__reco.onresult({ results: [[{ transcript: 'x'.repeat(6000) }]] }));
    assert.equal((await p.locator('textarea').inputValue()).length, 5000);
    assert.match(await p.locator('.dictado').innerText(), /Has llegado al máximo/);
    assert.equal(await p.evaluate(() => window.__paro), 1);
    await ctx.close();

    // Al terminar, los signos: solo de lo dictado, detrás de lo que ya había escrito (RF-16.24b).
    ({ ctx, p, peticiones } = await escenario(navegador, { reco: 'available' }));
    let pedido = null;
    await ctx.route('**/api/entrevista/puntuar', async (r) => {
      pedido = r.request().postDataJSON();
      await r.fulfill({ json: { texto: 'Atendía mesas. Y cajas.' } });
    });
    await p.locator('textarea').fill('Ya escrito.');
    await p.locator('button[aria-label="Dictar"]').click();
    await p.evaluate(() => window.__reco.onresult({ results: [[{ transcript: 'atendía mesas y cajas' }]] }));
    await p.locator('button[aria-label="Terminar de dictar"]').click();
    await p.evaluate(() => window.__reco.onend());
    await p.waitForTimeout(300);
    assert.deepEqual(pedido, { texto: 'atendía mesas y cajas' });
    assert.equal(await p.locator('textarea').inputValue(), 'Ya escrito. Atendía mesas. Y cajas.');
    // «Descartar» no pide nada.
    pedido = null;
    await p.locator('button[aria-label="Dictar"]').click();
    await p.evaluate(() => window.__reco.onresult({ results: [[{ transcript: 'no vale' }]] }));
    await p.locator('button:has-text("Descartar")').click();
    await p.evaluate(() => window.__reco.onend());
    await p.waitForTimeout(300);
    assert.equal(pedido, null);
    await ctx.close();

    // Solo en la nube: aviso antes del primer uso; «Usar el dictado» registra el consentimiento.
    ({ ctx, p, peticiones } = await escenario(navegador, { reco: 'unavailable', consentimiento: false }));
    assert.match(await p.locator('.dictado').innerText(), /tu voz se envía a su fabricante/);
    assert.equal(await p.locator('button[aria-label="Dictar"]').isVisible(), false);
    await p.locator('button:has-text("Usar el dictado")').click();
    await p.waitForTimeout(300);
    assert.ok(peticiones.includes('POST /api/cuenta/consentimientos'));
    assert.equal(await p.locator('button[aria-label="Dictar"]').isVisible(), true);
    await ctx.close();

    // «Prefiero escribir»: sin botón y sin consentimiento.
    ({ ctx, p, peticiones } = await escenario(navegador, { reco: 'unavailable', consentimiento: false }));
    await p.locator('button:has-text("Prefiero escribir")').click();
    assert.equal(await p.locator('button[aria-label="Dictar"]').isVisible(), false);
    assert.ok(!peticiones.some((x) => x.startsWith('POST')));
    await ctx.close();

    // Con el consentimiento ya dado no vuelve a preguntar; ninguna petición lleva audio (solo GET y el POST).
    ({ ctx, p, peticiones } = await escenario(navegador, { reco: 'unavailable', consentimiento: true }));
    assert.equal(await p.locator('button[aria-label="Dictar"]').isVisible(), true);
    assert.ok(peticiones.every((x) => x === 'GET /' || x === 'GET /api/cuenta/consentimientos'), peticiones.join());
    await ctx.close();

    // Hay que bajar el idioma: se ofrece una vez; «Ahora no» pasa a la nube y no vuelve a ofrecerlo.
    ({ ctx, p, peticiones } = await escenario(navegador, { reco: 'downloadable', consentimiento: false }));
    await p.locator('button[aria-label="Dictar"]').click();
    assert.match(await p.locator('.dictado').innerText(), /descargar el idioma/);
    await p.locator('button:has-text("Ahora no")').click();
    await p.waitForTimeout(300);
    assert.match(await p.locator('.dictado').innerText(), /tu voz se envía a su fabricante/);
    await ctx.close();

    console.log('ok: dictado');
  } finally {
    await navegador.close();
  }
})().catch((e) => { console.error(e); process.exit(1); });
