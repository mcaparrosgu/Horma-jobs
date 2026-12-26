// Las imágenes de la portada (spec 021, RF-21.45): recortes de la demo, con sus datos inventados.
// Uso: node tests/demo.js && node tests/portada_imagenes.js
const path = require('node:path');

const playwright = require('./playwright_local');
const { servir } = require('./demo');

const SALIDA = path.join(__dirname, '..', 'horma', 'web', 'static', 'portada');
// Fuera del recorte: el menú flotante, la cabecera y el aviso de la demo.
const SIN_MARCO = 'header, body > :not(main):not(dialog), .con-menu { display: none !important; }'
  // Los recortes sin borde propio, con aire; de la entrevista, solo hasta la pregunta.
  + ' .porque-cuerpo, #entrevista-cuerpo { padding: 16px !important; }'
  + ' #entrevista-cuerpo :has(> .pregunta-entrevista) ~ * { display: none !important; }';

const abrir = (p) => p.locator('li.tarjeta-oferta', { hasText: 'Camarero de terraza' });
const IMAGENES = [
  ['oferta', '/ofertas', abrir],
  ['porque', '/ofertas', async (p) => {
    const tarjeta = abrir(p);
    await tarjeta.locator('.chevron').click();
    return tarjeta.locator('.porque-cuerpo');
  }],
  ['carta', '/candidaturas/2', (p) => p.locator('.cv-hoja').last()],
  ['entrevista', '/entrevista', (p) => p.locator('#entrevista-cuerpo')],
];

(async () => {
  const servidor = await servir();
  const navegador = await playwright().chromium.launch({ channel: 'chrome' });
  try {
    for (const tema of ['light', 'dark']) {
      const ctx = await navegador.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2,
        colorScheme: tema, bypassCSP: true, serviceWorkers: 'block' });
      const p = await ctx.newPage();
      for (const [nombre, ruta, elemento] of IMAGENES) {
        await p.goto(`http://127.0.0.1:${servidor.address().port}${ruta}`, { waitUntil: 'networkidle' });
        await p.addStyleTag({ content: SIN_MARCO });
        const destino = await elemento(p);
        const fichero = `${nombre}${tema === 'dark' ? '-oscuro' : ''}.png`;
        await destino.screenshot({ path: path.join(SALIDA, fichero), animations: 'disabled' });
        const caja = await destino.boundingBox();
        console.log(fichero, Math.round(caja.width), Math.round(caja.height));
      }
      await ctx.close();
    }
  } finally {
    await navegador.close();
    servidor.close();
  }
})();
