// La entrevista como conversación (spec 021, T07; RF-21.33 a 21.39), en un navegador y con la API simulada.
// Uso: node tests/entrevista_navegador.js   (no necesita la API).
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
const TIPOS = { '.js': 'text/javascript', '.css': 'text/css' };
const PREGUNTA = (n, texto, mas = {}) => ({ n, texto, parte: 1, tipos: [], clave: `catalogo:${n}`,
  origen: 'catalogo', respondida: false, hueco: null, experiencia_indice: null, ...mas });
const RESPUESTA = { id: 1, clave: 'catalogo:1', pregunta: 'Primera pregunta', prefiere_no: false, respuesta: 'Atendía mesas.' };
const enCurso = () => ({ estado: 'en_curso', sin_responder: 2, respuestas: [RESPUESTA], dificiles: false, seguimiento: null,
  preguntas: [PREGUNTA(1, 'Primera pregunta', { respondida: true }),
    PREGUNTA(2, 'Segunda pregunta', { experiencia_indice: 0 }), PREGUNTA(3, 'Tercera pregunta')] });
const NADA = { sin_responder: 0, respuestas: [], preguntas: [], dificiles: false, seguimiento: null };
const DELICADOS = 'Cuenta solo lo profesional. No hace falta que hables de salud';

async function abrir(navegador, datos) {
  const ctx = await navegador.newContext({ viewport: { width: 390, height: 844 } });
  const api = { datos, falloCarga: false, falloGuardado: false, enviado: [] };
  await ctx.route('**/*', async (r) => {
    const u = new URL(r.request().url());
    const metodo = r.request().method();
    if (u.pathname === '/entrevista') return r.fulfill({ contentType: 'text/html', body: leer('entrevista.html') });
    if (u.pathname.startsWith('/static/')) {
      const f = u.pathname.slice('/static/'.length);
      if (!TIPOS[path.extname(f)]) return r.abort();
      return r.fulfill({ contentType: TIPOS[path.extname(f)], body: leer(f) });
    }
    if (u.pathname === '/api/yo') return r.fulfill({ json: { csrf: 'x', admin: false, te_toca: 0 } });
    if (u.pathname === '/api/entrevista' && metodo === 'GET') {
      if (api.falloCarga) return r.fulfill({ status: 500, json: { detail: 'No se pudo cargar.' } });
      return r.fulfill({ json: api.datos });
    }
    if (u.pathname === '/api/entrevista/respuestas' && metodo === 'POST') {
      api.enviado.push(r.request().postDataJSON());
      if (api.falloGuardado) return r.fulfill({ status: 500, json: { detail: 'No se pudo guardar.' } });
      api.datos.preguntas[1].respondida = true;
      api.datos.respuestas.push({ id: 2, clave: 'catalogo:2', pregunta: 'Segunda pregunta', prefiere_no: false,
        respuesta: r.request().postDataJSON().respuesta });
      return r.fulfill({ status: 201, json: {} });
    }
    if (u.pathname.startsWith('/api/entrevista/respuestas/') && metodo === 'DELETE') return r.fulfill({ status: 204 });
    if (u.pathname === '/api/cuenta/consentimientos') return r.fulfill({ json: [] });
    return r.fulfill({ status: 404, json: {} });
  });
  const p = await ctx.newPage();
  const errores = [];
  p.on('pageerror', (e) => errores.push(e.message));
  await p.goto('http://localhost/entrevista');
  await p.waitForTimeout(600);
  return { ctx, p, api, errores };
}

// El aviso de datos, entero, es el primer mensaje y va antes de cualquier caja.
async function avisoPrimero(p) {
  const primero = p.locator('#entrevista-cuerpo .mensaje').first();
  assert.ok((await primero.innerText()).startsWith(DELICADOS), await primero.innerText());
  assert.match(await primero.innerText(), /puede escaparse alguno\./);
  assert.ok(await p.evaluate(() => {
    const aviso = document.querySelector('#entrevista-cuerpo .mensaje');
    return [...document.querySelectorAll('#entrevista textarea')]
      .every((t) => aviso.compareDocumentPosition(t) & Node.DOCUMENT_POSITION_FOLLOWING);
  }));
}

const antes = (p, a, b) => p.evaluate(([x, y]) => !!(document.querySelector(x)
  .compareDocumentPosition(document.querySelector(y)) & Node.DOCUMENT_POSITION_FOLLOWING), [a, b]);

(async () => {
  const { chromium } = playwright();
  const navegador = await chromium.launch({ channel: 'chrome' });
  try {
    // Sin empezar
    let { ctx, p, api, errores } = await abrir(navegador, { ...NADA, estado: 'sin_empezar' });
    await avisoPrimero(p);
    assert.equal(await p.getByRole('button', { name: 'Empezar mi entrevista' }).isVisible(), true);
    assert.equal(await p.locator('#entrevista textarea').count(), 0);
    await ctx.close();

    // Preparando
    ({ ctx, p, api, errores } = await abrir(navegador, { ...NADA, estado: 'preparando' }));
    await avisoPrimero(p);
    assert.match(await p.locator('#entrevista-cuerpo').innerText(), /Preparando tus preguntas/);
    await ctx.close();

    // En curso: la conversación y la caja
    ({ ctx, p, api, errores } = await abrir(navegador, enCurso()));
    await avisoPrimero(p);
    const cuerpo = () => p.locator('#entrevista-cuerpo').innerText();
    assert.match(await cuerpo(), /Pregunta 2 de 3/);
    assert.match(await cuerpo(), /Atendía mesas\./);
    for (const nombre of ['Editar', 'Borrar', 'Guardar y seguir', 'Dame una orientación',
      'Ideas para medir mis logros', 'Saltar', 'Terminar por hoy']) {
      assert.equal(await p.getByRole('button', { name: nombre, exact: true }).isVisible(), true, nombre);
    }
    const caja = '.entrevista-pregunta textarea';
    assert.ok(await antes(p, '.entrevista-pregunta .chips-estado', caja));
    assert.ok(await antes(p, caja, '.entrevista-pregunta .solo-profesional'));
    assert.equal(await p.locator('.solo-profesional').innerText(), 'Cuenta solo lo profesional');
    // El contador, solo cerca de 5.000
    const contador = p.locator('.entrevista-pregunta .contador');
    await p.locator(caja).fill('corto');
    assert.equal(await contador.isVisible(), false);
    await p.locator(caja).fill('x'.repeat(4600));
    assert.equal(await contador.innerText(), '4600 de 5000');
    // Falla el guardado: mensaje, «Reintentar» y lo escrito sigue ahí
    await p.locator(caja).fill('Lo que cuento ahora.');
    api.falloGuardado = true;
    await p.getByRole('button', { name: 'Guardar y seguir' }).click();
    await p.waitForTimeout(400);
    assert.match(await cuerpo(), /No se pudo guardar\./);
    assert.equal(await p.locator(caja).inputValue(), 'Lo que cuento ahora.');
    // Falla la carga con algo sin enviar: no se pierde
    api.falloCarga = true;
    await p.getByRole('button', { name: 'Borrar', exact: true }).click();
    await p.getByRole('button', { name: 'Borrar: confirmar' }).click();
    await p.waitForTimeout(400);
    assert.match(await p.locator('#entrevista-fallo').innerText(), /No se pudo cargar\./);
    assert.equal(await p.locator(caja).inputValue(), 'Lo que cuento ahora.');
    api.falloCarga = false;
    await p.locator('#entrevista-fallo').getByRole('button', { name: 'Reintentar' }).click();
    await p.waitForTimeout(400);
    assert.equal(await p.locator('#entrevista-fallo').innerText(), '');
    assert.equal(await p.locator(caja).inputValue(), 'Lo que cuento ahora.');
    // Reintentar el guardado: la respuesta se pliega y el foco va a la pregunta nueva, anunciada
    await p.getByRole('button', { name: 'Guardar y seguir' }).click();
    await p.waitForTimeout(300);
    api.falloGuardado = false;
    await p.getByRole('button', { name: 'Reintentar' }).click();
    await p.waitForTimeout(500);
    assert.equal(api.enviado.at(-1).respuesta, 'Lo que cuento ahora.');
    assert.equal(await p.locator('.respuesta-plegada').last().innerText(), 'Lo que cuento ahora.');
    assert.equal(await p.evaluate(() => document.activeElement.textContent), 'Tercera pregunta');
    assert.equal(await p.locator('#avance-entrevista').textContent(), 'Pregunta 3 de 3');
    assert.equal(await p.locator(caja).inputValue(), '');
    assert.deepEqual(errores, []);
    await ctx.close();

    // No carga: qué ha pasado y «Reintentar», nunca en blanco
    ({ ctx, p, api, errores } = await abrir(navegador, enCurso()));
    api.falloCarga = true;
    await p.reload();
    await p.waitForTimeout(600);
    assert.match(await p.locator('#entrevista').innerText(), /No se pudo cargar\./);
    api.falloCarga = false;
    await p.getByRole('button', { name: 'Reintentar' }).click();
    await p.waitForTimeout(400);
    assert.match(await p.locator('#entrevista-cuerpo').innerText(), /Segunda pregunta/);
    await ctx.close();

    // Hecha
    ({ ctx, p, api, errores } = await abrir(navegador, { ...NADA, estado: 'hecha', respuestas: [RESPUESTA] }));
    await avisoPrimero(p);
    assert.match(await p.locator('#entrevista-cuerpo').innerText(), /Has terminado tu entrevista/);
    assert.match(await p.locator('.respuesta-plegada').innerText(), /Atendía mesas/);
    assert.equal(await p.getByRole('button', { name: 'Contar algo más' }).isVisible(), true);
    assert.deepEqual(errores, []);
    await ctx.close();

    console.log('ok: entrevista');
  } finally {
    await navegador.close();
  }
})().catch((e) => { console.error(e); process.exit(1); });
