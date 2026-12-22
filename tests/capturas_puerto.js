// Puerto de la copia temporal de `capturas.js`: un ajuste por carril (D-260). Manda el entorno; si no, el `.env` del
// worktree; si no, 8010. Se lee solo esta clave, sin cargar los secretos del `.env` en el entorno.
const fs = require('node:fs');
const path = require('node:path');

module.exports = (entorno = process.env, fichero = path.join(__dirname, '..', '.env')) => {
  if (entorno.CAPTURAS_PUERTO) return entorno.CAPTURAS_PUERTO;
  const texto = fs.existsSync(fichero) ? fs.readFileSync(fichero, 'utf8') : '';
  return texto.match(/^CAPTURAS_PUERTO=(\d+)/m)?.[1] || '8010';
};
