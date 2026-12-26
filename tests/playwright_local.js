// Playwright instalado, o el de la caché de `npx` (lo usan `capturas.js` y `demo.js`).
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');

module.exports = () => {
  try { return require('playwright'); } catch {}
  const cache = path.join(process.env.LOCALAPPDATA || path.join(os.homedir(), '.npm'),
    process.env.LOCALAPPDATA ? 'npm-cache' : '', '_npx');
  for (const d of fs.existsSync(cache) ? fs.readdirSync(cache) : []) {
    const p = path.join(cache, d, 'node_modules', 'playwright');
    if (fs.existsSync(p)) return require(p);
  }
  throw new Error('Falta Playwright: ejecuta una vez «npx playwright --version»');
};
