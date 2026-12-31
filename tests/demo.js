// La demo pública (spec 021, bloque X): genera `demo-publica/`, una Horma de solo ficheros con datos inventados.
// Uso: node tests/demo.js   (con DEMO_CAPTURAS=<carpeta>, además fotografía cada página a 390 y 1280 px)
// Levanta una Horma desechable con su propio Compose (base vacía, sin ningún secreto ni clave del modelo), graba
// las respuestas recorriendo las pantallas, copia las pantallas tal como son, comprueba lo generado y la borra.
// Si algo falla, borra lo generado y dice qué.
const { execFileSync } = require('node:child_process');
const fs = require('node:fs');
const http = require('node:http');
const os = require('node:os');
const path = require('node:path');

const playwright = require('./playwright_local');
const RESPONSABLE = require('./demo_responsable');

const RAIZ = path.join(__dirname, '..');
const ESTATICOS = path.join(RAIZ, 'horma', 'web', 'static');
const SALIDA = path.join(RAIZ, 'demo-publica');
const PUERTO_API = Number(process.env.DEMO_PUERTO || 8120);
const API = `http://localhost:${PUERTO_API}`;
const INSTANTE = '2027-01-04T10:00:00+00:00';   // todas las fechas, la misma: volver a generarla da lo mismo

// ---------------------------------------------------------------- comprobación (RF-21.68 y 21.68b)

const DE_TEXTO = new Set(['.html', '.js', '.json', '.css', '.svg', '.webmanifest', '.txt', '.md']);
const CLAVE = /sk-ant-[\w-]{10,}|sk_(?:live|test)_\w{10,}|AIza[\w-]{30,}|AKIA[0-9A-Z]{16}|GOCSPX-[\w-]{10,}|apify_api_\w{10,}|\bfc-[0-9a-f]{32}|-----BEGIN [A-Z ]*PRIVATE KEY-----/;
const CORREO = /[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/g;
const NIF = /\b(?:\d{8}|[XYZ]-?\d{7})-?[A-Z]\b/gi;

const ficheros = (carpeta) => fs.readdirSync(carpeta, { withFileTypes: true }).flatMap((e) => {
  const ruta = path.join(carpeta, e.name);
  return e.isDirectory() ? ficheros(ruta) : [ruta];
});

function comprobar(carpeta) {
  const fallos = [];
  for (const ruta of ficheros(carpeta)) {
    if (!DE_TEXTO.has(path.extname(ruta))) continue;
    const texto = fs.readFileSync(ruta, 'utf8');
    const en = path.relative(carpeta, ruta);
    for (const c of texto.match(CORREO) || []) if (!c.endsWith('.test')) fallos.push(`${en}: correo «${c}»`);
    for (const n of texto.match(NIF) || []) if (n !== RESPONSABLE.nif) fallos.push(`${en}: NIF o NIE «${n}»`);
    if (CLAVE.test(texto)) fallos.push(`${en}: una clave`);
    if (/hormajobs\.com/i.test(texto)) fallos.push(`${en}: hormajobs.com`);
  }
  let legal;
  try {
    const texto = fs.readFileSync(path.join(carpeta, 'grabado.js'), 'utf8');
    const grabado = JSON.parse(texto.slice(texto.indexOf('=') + 1).trim().replace(/;$/, ''));
    legal = grabado.respuestas['GET /api/legal'].body.responsable;
  } catch {}
  if (!legal || Object.entries(RESPONSABLE).some(([k, v]) => legal[k] !== v)) {
    fallos.push('grabado.js: el bloque legal no lleva la responsable inventada');
  }
  return fallos;
}

// ---------------------------------------------------------------- la Horma desechable

function compose() {
  const ca = path.join(RAIZ, '.ca-local', 'ca.crt');   // el PC de Mar (D-216)
  const conCa = fs.existsSync(ca);
  const clave = 'solo-para-la-demo';
  const url = (rol) => `postgresql+psycopg://${rol}:${clave}@postgres:5432/horma`;
  return {
    ...(conCa ? { secrets: { ca_local: { file: ca } } } : {}),
    services: {
      postgres: {
        image: 'postgres:16',
        environment: { POSTGRES_USER: 'horma', POSTGRES_PASSWORD: clave, POSTGRES_DB: 'horma',
          HORMA_APP_PASSWORD: clave, HORMA_MIGRADOR_PASSWORD: clave },
        volumes: [`${path.join(RAIZ, 'docker', 'postgres')}:/docker-entrypoint-initdb.d:ro`],
        tmpfs: ['/var/lib/postgresql/data'],
        healthcheck: { test: ['CMD-SHELL', 'pg_isready -h 127.0.0.1 -U horma -d horma'], interval: '3s', retries: 20 },
      },
      api: {
        build: { context: RAIZ, ...(conCa ? { secrets: ['ca_local'] } : {}) },
        command: 'uvicorn horma.web.main:crear_app --factory --host 0.0.0.0 --port 8000',
        ports: [`127.0.0.1:${PUERTO_API}:8000`],
        depends_on: { postgres: { condition: 'service_healthy' } },
        environment: {
          DATABASE_URL: url('horma_app'), DATABASE_URL_MIGRACIONES: url('horma_migrador'),
          APP_ENV: 'development', SESSION_SECRET: clave, ANTHROPIC_API_KEY: '',
          HORMA_CLAVE_DATOS: `${Buffer.from('demo'.repeat(8)).toString('base64url')}=`,
          HORMA_DOMINIO_CORREO: 'demo.test',
          ...Object.fromEntries(Object.entries(RESPONSABLE).map(([k, v]) => [`HORMA_RESPONSABLE_${k.toUpperCase()}`, v])),
        },
      },
    },
  };
}

// ---------------------------------------------------------------- las pantallas

// Página de la demo → HTML de Horma del que sale.
function paginas(candidaturas) {
  return {
    '/ofertas': 'ofertas.html',
    '/candidaturas': 'candidaturas.html',
    ...Object.fromEntries(candidaturas.map((id) => [`/candidaturas/${id}`, 'candidatura.html'])),
    '/candidaturas/ejemplo': 'candidatura.html',
    '/entrevista': 'entrevista.html',
    '/perfil': 'perfil.html',
    '/perfil/documentos': 'perfil.html',
    '/perfil/como-escribes': 'perfil.html',
    '/cuenta': 'configuracion.html',
    '/envio-automatico': 'envio-automatico.html',
  };
}

// Lo de `static/` que no va en la demo (RF-21.69): la portada, las legales, Admin y la entrada.
const FUERA = /(\.html|^portada|^(sw|recuperar|politica-nueva|ingesta|costes|catalogo|envios|alertas-empleo)\.js)$/;

// Remitentes de las alertas de empleo: van en `textos.js`, pero su pantalla no está en la demo (RF-21.68).
const REMITENTES = /donotreply@jobalert\.indeed\.com|jobalerts-noreply@linkedin\.com|ofertas@push\.infojobs\.net/g;

const CSP = "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; "
  + "object-src 'none'; base-uri 'none'; form-action 'none'; manifest-src 'self'";

function copiarPantallas(destino) {
  fs.mkdirSync(destino, { recursive: true });
  fs.cpSync(ESTATICOS, path.join(destino, 'static'), { recursive: true,
    filter: (origen) => !FUERA.test(path.relative(ESTATICOS, origen)) });
  const textos = path.join(destino, 'static', 'textos.js');
  fs.writeFileSync(textos, fs.readFileSync(textos, 'utf8').replace(REMITENTES, 'alertas@ejemplo.test'));
  fs.copyFileSync(path.join(ESTATICOS, 'manifest.webmanifest'), path.join(destino, 'manifest.webmanifest'));
  fs.copyFileSync(path.join(ESTATICOS, 'iconos', 'favicon.ico'), path.join(destino, 'favicon.ico'));
}

function escribir(grabado, rutas) {
  copiarPantallas(SALIDA);
  fs.copyFileSync(path.join(__dirname, 'demo_respuestas.js'), path.join(SALIDA, 'demo_respuestas.js'));
  fs.writeFileSync(path.join(SALIDA, 'grabado.js'), `window.DEMO_GRABADO = ${JSON.stringify(grabado, null, 1)};\n`);
  const meta = `<meta http-equiv="Content-Security-Policy" content="${CSP}">`;
  for (const [ruta, archivo] of Object.entries(rutas)) {
    const html = fs.readFileSync(path.join(ESTATICOS, archivo), 'utf8').replace(/<meta charset[^>]*>/i,
      (charset) => `${charset}\n  ${meta}\n  <script src="/grabado.js"></script>\n  <script src="/demo_respuestas.js"></script>`);
    if (!html.includes('demo_respuestas.js')) throw new Error(`${archivo}: sin <meta charset> donde enganchar la demo`);
    const destino = path.join(SALIDA, `${ruta.slice(1)}.html`);
    fs.mkdirSync(path.dirname(destino), { recursive: true });
    fs.writeFileSync(destino, html);
  }
  fs.writeFileSync(path.join(SALIDA, 'index.html'), '<!doctype html>\n<html lang="es"><head><meta charset="utf-8">'
    + `${meta}<meta http-equiv="refresh" content="0; url=/ofertas"><title>Horma · demo</title></head>\n`
    + '<body><p><a href="/ofertas">Demo con datos inventados</a></p></body></html>\n');
  fs.writeFileSync(path.join(SALIDA, 'vercel.json'), `${JSON.stringify({ cleanUrls: true, headers: [{ source: '/(.*)',
    headers: [{ key: 'Content-Security-Policy', value: `${CSP}; frame-ancestors 'none'` },
      { key: 'X-Content-Type-Options', value: 'nosniff' }, { key: 'Referrer-Policy', value: 'no-referrer' }] }] }, null, 2)}\n`);
}

// Sirve `demo-publica/` como lo haría el alojamiento: direcciones sin «.html».
function servir() {
  const TIPOS = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css',
    '.json': 'application/json', '.svg': 'image/svg+xml', '.png': 'image/png', '.ico': 'image/x-icon',
    '.woff2': 'font/woff2', '.webmanifest': 'application/manifest+json' };
  const servidor = http.createServer((req, res) => {
    const ruta = decodeURIComponent(new URL(req.url, 'http://demo').pathname);
    const base = path.join(SALIDA, path.normalize(ruta === '/' ? '/index.html' : ruta));
    const archivo = [base, `${base}.html`].find((f) => f.startsWith(SALIDA) && fs.existsSync(f) && fs.statSync(f).isFile());
    if (!archivo) { res.writeHead(404); res.end(); return; }
    res.writeHead(200, { 'Content-Type': TIPOS[path.extname(archivo)] || 'application/octet-stream' });
    fs.createReadStream(archivo).pipe(res);
  });
  return new Promise((ok) => servidor.listen(0, '127.0.0.1', () => ok(servidor)));
}

// Pulsa todo lo que se puede pulsar, también dentro de las ventanas: así se piden todas las respuestas.
async function recorrer(p, url) {
  const ir = async () => {
    await p.goto(url, { waitUntil: 'load' });
    await p.waitForLoadState('networkidle', { timeout: 8000 }).catch(() => {});
    await p.evaluate(() => document.querySelectorAll('details').forEach((d) => { d.open = true; }));
    await p.waitForTimeout(300);
  };
  const pulsar = async (boton) => {
    await boton.click({ timeout: 800 }).catch(() => {});
    await p.waitForTimeout(200);
  };
  await ir();
  const todos = () => p.locator('button:visible, summary:visible');
  for (let i = 0; i < Math.min(await todos().count(), 80); i++) {
    await pulsar(todos().nth(i));
    const dentro = p.locator('dialog[open] button:visible, dialog[open] summary:visible');
    for (let j = 0; j < Math.min(await dentro.count(), 15); j++) await pulsar(dentro.nth(j));
    await p.keyboard.press('Escape');
    if (new URL(p.url()).pathname !== new URL(url).pathname) await ir();
  }
  await p.waitForLoadState('networkidle', { timeout: 8000 }).catch(() => {});
}

const ANCHOS = [390, 1280];
const contexto = (navegador, ancho, tema = 'light') => navegador.newContext({ viewport: { width: ancho, height: 844 },
  colorScheme: tema, isMobile: ancho < 900, hasTouch: ancho < 900, serviceWorkers: 'block' });

const fijar = (valor) => (typeof valor === 'string'
  ? valor.replace(/\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:?\d{2})?/g, INSTANTE)
  : Array.isArray(valor) ? valor.map(fijar)
    : valor && typeof valor === 'object' ? Object.fromEntries(Object.entries(valor).map(([k, v]) => [k, fijar(v)]))
      : valor);

async function grabar(navegador, cookie) {
  const respuestas = {};
  const pedir = async (ruta) => {
    const r = await fetch(API + ruta, { headers: { Cookie: `horma_sesion=${cookie}` } });
    if (!r.ok) throw new Error(`${ruta}: ${r.status}`);
    return r.json();
  };
  const tablero = await pedir('/api/candidaturas');
  const candidaturas = tablero.columnas.flatMap((c) => c.candidaturas).map((c) => c.id).sort((a, b) => a - b);
  const rutas = paginas(candidaturas);
  // El bloque legal se graba siempre: la comprobación mira que lleve la responsable inventada.
  respuestas['GET /api/legal'] = { status: 200, body: await pedir('/api/legal') };
  for (const ancho of ANCHOS) {
    const ctx = await contexto(navegador, ancho);
    await ctx.addCookies([{ name: 'horma_sesion', value: cookie, url: API }]);
    await ctx.route('**/*', (r) => (r.request().method() === 'GET' ? r.continue() : r.abort()));
    await ctx.route('**/api/recomendar', (r) => r.fulfill({ json: { motivo: 'sin_pendientes', tarea_id: null } }));
    const pendientes = [];
    ctx.on('response', (r) => {
      const u = new URL(r.url());
      if (r.request().method() !== 'GET' || u.origin !== API || !/^\/(api|ofertas\/url)\//.test(u.pathname)) return;
      if (!(r.headers()['content-type'] || '').includes('application/json')) return;
      pendientes.push(r.json().then((body) => { respuestas[`GET ${u.pathname}${u.search}`] = { status: r.status(), body }; }, () => {}));
    });
    const p = await ctx.newPage();
    for (const ruta of Object.keys(rutas)) {
      await recorrer(p, API + ruta + (ruta.endsWith('/ejemplo') ? '?ejemplo' : ''));
    }
    await Promise.all(pendientes);
    await ctx.close();
  }
  const ordenadas = Object.fromEntries(Object.keys(respuestas).sort().map((k) => [k, fijar(respuestas[k])]));
  return { rutas, grabado: { paginas: ['/', ...Object.keys(rutas)], respuestas: ordenadas } };
}

// La demo ya escrita, servida como ficheros: ninguna petición sin grabar ni hacia fuera, aviso y campos apagados.
async function revisar(navegador, rutas) {
  const fallos = new Set();
  const servidor = await servir();
  const base = `http://127.0.0.1:${servidor.address().port}`;
  const capturas = process.env.DEMO_CAPTURAS;
  if (capturas) fs.mkdirSync(capturas, { recursive: true });
  try {
    for (const ancho of ANCHOS) {
      const ctx = await contexto(navegador, ancho);
      ctx.on('request', (r) => { if (!r.url().startsWith(base) && !r.url().startsWith('data:')) fallos.add(`petición hacia fuera: ${r.url()}`); });
      ctx.on('response', (r) => { if (r.status() >= 400) fallos.add(`sin fichero: ${new URL(r.url()).pathname}`); });
      const p = await ctx.newPage();
      p.on('console', (m) => { if (m.type() === 'error') fallos.add(`consola: ${m.text()}`); });
      p.on('pageerror', (e) => fallos.add(`error en la página: ${e.message}`));
      for (const ruta of Object.keys(rutas)) {
        const url = base + ruta + (ruta.endsWith('/ejemplo') ? '?ejemplo' : '');
        await recorrer(p, url);
        await p.evaluate(() => { localStorage.clear(); sessionStorage.clear(); });   // como en la primera visita
        await p.goto(url, { waitUntil: 'load' });
        await p.waitForTimeout(800);
        const mal = await p.evaluate(() => ({
          aviso: !document.querySelector('.demo-marca'),
          campos: [...document.querySelectorAll('input, textarea')].filter((c) => !c.disabled
            && !['checkbox', 'radio', 'range', 'button', 'submit', 'reset', 'hidden'].includes(c.type)).length,
        }));
        if (mal.aviso) fallos.add(`${ruta}: sin el aviso de demo`);
        if (mal.campos) fallos.add(`${ruta}: ${mal.campos} campos activos`);
        if (capturas) {
          for (const tema of ['light', 'dark']) {
            await p.emulateMedia({ colorScheme: tema });
            await p.screenshot({ path: path.join(capturas, `demo${ruta.replaceAll('/', '-')}-${ancho}-${tema}.png`), fullPage: true });
          }
        }
      }
      await ctx.close();
    }
  } finally {
    servidor.close();
  }
  return [...fallos];
}

async function main() {
  const { chromium } = playwright();
  const carpeta = fs.mkdtempSync(path.join(os.tmpdir(), 'horma-demo-'));
  const fichero = path.join(carpeta, 'compose.json');
  fs.writeFileSync(fichero, JSON.stringify(compose()));
  const dc = (args, input) => execFileSync('docker', ['compose', '-p', 'horma-demo', '-f', fichero, ...args],
    { input, encoding: 'utf8' }).trim();
  let navegador;
  let fallos = ['la demo no se ha terminado de generar'];
  fs.rmSync(SALIDA, { recursive: true, force: true });
  try {
    dc(['down', '-v', '--remove-orphans']);   // siempre desde una base vacía
    dc(['up', '-d', '--wait', 'postgres']);
    dc(['run', '--rm', '-T', '--build', 'api', 'alembic', 'upgrade', 'head']);
    dc(['up', '-d', 'api']);
    const cookie = dc(['exec', '-T', 'api', 'python', '-'], fs.readFileSync(path.join(__dirname, 'demo_datos.py'), 'utf8'));
    for (let i = 0; i < 60; i++) {
      try { if ((await fetch(`${API}/salud`)).ok) break; } catch {}
      await new Promise((r) => setTimeout(r, 500));
    }
    navegador = await chromium.launch({ channel: 'chrome' });
    const { rutas, grabado } = await grabar(navegador, cookie);
    escribir(grabado, rutas);
    fallos = [...comprobar(SALIDA), ...await revisar(navegador, rutas)];
  } finally {
    if (navegador) await navegador.close();
    try { dc(['down', '-v', '--remove-orphans']); } catch (e) { console.error(e.message); }
    fs.rmSync(carpeta, { recursive: true, force: true });
    if (fallos.length) fs.rmSync(SALIDA, { recursive: true, force: true });
  }
  if (fallos.length) {
    console.error(`La demo no vale y se ha borrado:\n- ${fallos.join('\n- ')}`);
    process.exitCode = 1;
  } else console.log(`Demo lista en ${SALIDA}`);
}

module.exports = { comprobar, copiarPantallas, servir };
if (require.main === module) main();
