// Capturas de las pantallas a 390 y 1280 px, en claro y en oscuro (RF-6.4b), contra la Horma local.
// Uso: node tests/capturas.js [carpeta]   (antes: docker compose up -d --build)
// Levanta una copia temporal de la API en el puerto 8010 (o CAPTURAS_PUERTO) con una cuenta de prueba (también admin), la llena
// con datos inventados y lo borra todo al terminar. Solo deja pasar peticiones GET: no encola ni gasta API.
const { execFileSync } = require('node:child_process');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');

// Puerto de la copia temporal: un ajuste por entorno (D-260), para que dos carriles no choquen.
const PUERTO = process.env.CAPTURAS_PUERTO || '8010';
const BASE = `http://localhost:${PUERTO}`;
const COPIA = `horma-capturas-${PUERTO}`;
const salida = process.argv[2] || path.join(os.tmpdir(), 'horma-capturas');
const solo = (process.argv[3] || '').split(',').filter(Boolean);   // p. ej. «ofertas,configuracion»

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

const docker = (args, input) => execFileSync('docker', args, { input, encoding: 'utf8' }).trim();
const pulsar = (selector) => async (p) => { await p.locator(selector).first().click(); await p.waitForTimeout(800); };

// «Envíala por mí» (011) vive en el detalle: se despliega una oferta con candidatura.
const abrirConCandidatura = async (p) => { await p.selectOption('#estado', 'candidatura'); await pulsar('button.chevron')(p); };

const pantallas = (candidatura) => [
  ['portada', '/', { anonima: true }],
  ['perfil', '/perfil'],
  ['perfil-ver-cv', '/perfil', { accion: pulsar('#cvs-subidos button:has-text("Ver")'), ventana: true }],
  ['ofertas', '/ofertas'],
  ['ofertas-aviso', '/ofertas', { aviso: true }],
  ['ofertas-corregir', '/ofertas', { aviso: true, accion: pulsar('button:has-text("Corregir explicación")') }],
  ['ofertas-con-candidatura', '/ofertas', { aviso: true, accion: async (p) => { await p.selectOption('#estado', 'candidatura'); await p.waitForTimeout(800); } }],
  ['ofertas-mias-primero', '/ofertas', { aviso: true, accion: async (p) => { await p.selectOption('#orden', 'propias'); await p.selectOption('#estado', 'candidatura'); await p.waitForTimeout(800); } }],
  ['ofertas-que-buscas', '/ofertas', { accion: pulsar('#que-buscas > summary') }],
  ['ofertas-anadir', '/ofertas', { accion: pulsar('#abrir-anadir'), ventana: true }],
  ['ofertas-envio-boton', '/ofertas', { accion: abrirConCandidatura }],
  ['ofertas-envio-ventana', '/ofertas', { accion: async (p) => { await abrirConCandidatura(p); await pulsar('button:has-text("Envíala por mí"):visible')(p); }, ventana: true }],
  ['candidaturas', '/candidaturas'],
  ['candidaturas-registro', '/candidaturas', { accion: pulsar('#enviadas-lista summary') }],
  ['candidaturas-parar', '/candidaturas', { accion: pulsar('#para-lista summary:has-text("Parar")') }],
  ['candidaturas-retirar', '/candidaturas', { accion: pulsar('#enviadas-lista summary:has-text("Retirar")') }],
  ['candidatura', `/candidaturas/${candidatura}`],
  ['configuracion', '/configuracion'],
  ['privacidad', '/privacidad', { anonima: true }],
  ['proveedores', '/proveedores', { anonima: true }],
  ['aviso-legal', '/aviso-legal', { anonima: true }],
  ['recuperar', '/recuperar', { anonima: true }],
  ['admin-ingesta', '/ingesta'],
  ['admin-ingesta-excluidos', '/ingesta', { excluidos: true, ventana: true, accion: async (p) => { await p.locator('#t-exclusiones').scrollIntoViewIfNeeded(); await p.waitForTimeout(500); } }],
  ['admin-ingesta-vigia', '/ingesta', { vigia: true, ventana: true, accion: async (p) => { await p.locator('#t-vigia').scrollIntoViewIfNeeded(); await p.waitForTimeout(500); } }],
  ['admin-ingesta-permiso', '/ingesta', { permiso: true, ventana: true, accion: async (p) => { await p.getByRole('button', { name: 'Anotar permiso' }).first().click(); await p.waitForTimeout(500); } }],
  ['admin-catalogo', '/catalogo'],
  ['admin-costes', '/costes'],
  ['admin-envios', '/envios'],
];

(async () => {
  const { chromium } = playwright();
  fs.mkdirSync(salida, { recursive: true });
  let navegador, id, fichero;
  try {
    docker(['compose', 'run', '-d', '--rm', '--no-deps', '--name', COPIA, '-p', `127.0.0.1:${PUERTO}:8000`,
      '-e', 'HORMA_ADMINS=prueba-capturas', 'api']);
    const [uid, cookie, candidatura, pdf] = docker(['exec', '-i', COPIA, 'python', '-'],
      fs.readFileSync(path.join(__dirname, 'capturas_datos.py'), 'utf8')).split(' ');
    id = uid;
    fichero = pdf;
    for (let i = 0; i < 40; i++) {
      try { if ((await fetch(BASE + '/salud')).ok) break; } catch {}
      await new Promise((r) => setTimeout(r, 500));
    }
    navegador = await chromium.launch({ channel: 'chrome' });
    for (const ancho of [390, 1280]) {
      for (const tema of ['light', 'dark']) {
        for (const [nombre, ruta, { anonima, accion, ventana, aviso, excluidos, permiso, vigia } = {}] of pantallas(candidatura).filter(([n]) => !solo.length || solo.some((x) => n.startsWith(x)))) {
          const ctx = await navegador.newContext({ viewport: { width: ancho, height: 844 }, colorScheme: tema,
            isMobile: ancho < 900, hasTouch: ancho < 900, serviceWorkers: 'block' });
          // La única escritura que se deja pasar: la dirección de Horma de la cuenta de prueba (ventana de envío).
          await ctx.route('**/*', (r) => (r.request().method() === 'GET' || r.request().url().endsWith('/api/envio/direccion')
            ? r.continue() : r.abort()));
          if (!anonima) await ctx.addCookies([{ name: 'horma_sesion', value: cookie, url: BASE }]);
          // «Pide menos de lo que tienes», las condiciones que faltan y «Mi valoración» (RF-12.25, 12.26 y 12.36) se
          // fuerzan en la respuesta: el catálogo no se toca.
          if (excluidos) await ctx.route('**/api/ingesta/resumen', async (r) => {
            const respuesta = await r.fetch();
            await r.fulfill({ response: respuesta, json: { ...(await respuesta.json()), exclusiones: ['empresa-de-prueba.es', 'otra-con-un-dominio-largo.com'] } });
          });
          // Informe del vigía (RF-14.30), con datos inventados: se fuerza en la respuesta y nada se guarda.
          if (vigia) await ctx.route('**/api/ingesta/resumen', async (r) => {
            const respuesta = await r.fetch();
            await r.fulfill({ response: respuesta, json: { ...(await respuesta.json()), vigia: { fecha: '2026-12-08', contenido: {
              fuentes: { sin_pasada_fuentes: [{ fuente: 'fuente-de-prueba-con-nombre-largo', horas: 31 }], avisos: [{ fuente: 'otra-fuente' }],
                bloqueos_403: [{ host: 'ejemplo.test' }], campos_bajos: [{ fuente: 'fuente-a', campo: 'salario', pct: 62, nuevo: true }] },
              robots: { cambios: [{ fuente: 'fuente-b' }] }, condiciones: { cambios: [] },
              candidatas: { nuevas: 3, calificadas: 10, pendientes: 12, tope_alcanzado: true } } } } });
          });
          // «A permiso» se fuerza en la respuesta sobre la primera fuente: nada se guarda.
          if (permiso) await ctx.route('**/api/ingesta/resumen', async (r) => {
            const respuesta = await r.fetch();
            const datos = await respuesta.json();
            Object.assign(datos.fuentes[0], { activa: false, apta: false, a_permiso: true, estado: 'activa' });
            await r.fulfill({ response: respuesta, json: datos });
          });
          if (aviso) await ctx.route('**/api/recomendaciones', async (r) => {
            const respuesta = await r.fetch();
            const datos = await respuesta.json();
            for (const o of datos.recomendaciones) {
              o.pide_menos = true;
              o.faltas = ['No dice el contrato', 'Sueldo que no se puede comparar: 12 EUR por hora'];
              o.salario = '12 EUR por hora';
            }
            const primera = datos.recomendaciones.filter((o) => !o.sin_puntuar && !o.candidatura && !o.descartada)
              .sort((a, b) => new Date(b.creada_en) - new Date(a.creada_en) || b.id - a.id)[0];
            if (primera) Object.assign(primera, { nota_usuaria: 40, veredicto: 'Poco compatible',
              correccion: { nota: 40, comentario: 'Piden carné de conducir y disponibilidad de fines de semana que no tengo.' } });
            await r.fulfill({ response: respuesta, json: datos });
          });
          const p = await ctx.newPage();
          const archivo = `${nombre}-${ancho}-${tema}.png`;
          try {
            await p.goto(BASE + ruta, { waitUntil: 'load', timeout: 60000 });
            await p.waitForLoadState('networkidle', { timeout: 8000 }).catch(() => {});
            if (accion) await accion(p);
            const total = await p.evaluate(() => document.documentElement.scrollWidth);
            await p.screenshot({ path: path.join(salida, archivo), fullPage: !ventana });
            console.log(total > ancho ? `DESBORDA (${total} px)` : 'ok', archivo);
          } catch (e) {
            console.log('FALLA', archivo, e.message.split('\n')[0]);
          }
          await ctx.close();
        }
      }
    }
  } finally {
    if (navegador) await navegador.close();
    if (/^\d+$/.test(id)) {
      docker(['exec', COPIA, 'rm', '-f', fichero]);
      docker(['compose', 'exec', '-T', 'postgres', 'sh', '-c',
        'psql -v ON_ERROR_STOP=1 -q -U "$POSTGRES_USER" -d "$POSTGRES_DB"'],
        fs.readFileSync(path.join(__dirname, 'capturas_borrar.sql'), 'utf8'));
    }
    try { docker(['rm', '-f', COPIA]); } catch {}
  }
  console.log(salida);
})();
