// Capturas de las pantallas a 390 y 1280 px, en claro y en oscuro (RF-6.4b), contra la Horma local.
// Uso: node tests/capturas.js [carpeta]   (antes: docker compose up -d --build)
// Levanta una copia temporal de la API en el puerto 8010 (o CAPTURAS_PUERTO, del entorno o del `.env`) con una cuenta de prueba (también admin), la llena
// con datos inventados y lo borra todo al terminar. Solo deja pasar peticiones GET: no encola ni gasta API.
const { execFileSync } = require('node:child_process');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const playwright = require('./playwright_local');
const RESPONSABLE = require('./demo_responsable');

// Puerto de la copia temporal: un ajuste por entorno (D-260), para que dos carriles no choquen.
const PUERTO = require('./capturas_puerto')();
const BASE = `http://localhost:${PUERTO}`;
const COPIA = `horma-capturas-${PUERTO}`;
let salida = process.argv[2] || path.join(os.tmpdir(), 'horma-capturas');
let solo = (process.argv[3] || '').split(',').filter(Boolean);   // p. ej. «ofertas,configuracion»

const elegida = (n) => !solo.length || solo.some((x) => n.startsWith(x));

const docker = (args, input) => execFileSync('docker', args, { input, encoding: 'utf8' }).trim();
const pulsar = (selector) => async (p) => { await p.locator(selector).first().click(); await p.waitForTimeout(800); };

// Costes con la venta abierta y gente por avisar (021, T12), sin encender el cobro.
const ventaAbierta = (ctx) => ctx.route('**/api/costes', async (r) => {
  const respuesta = await r.fetch();
  const datos = await respuesta.json();
  datos.avisame_venta = { abierta: true, por_avisar: 12, sin_salir: 1 };
  await r.fulfill({ response: respuesta, json: datos });
});

// «Envíala por mí» (011) vive en el detalle: se despliega una oferta con candidatura.
const abrirConCandidatura = async (p) => { await p.locator('#chips [data-estado="candidatura"]').click(); await pulsar('button.chevron')(p); };

const abrirMas = pulsar('.mas-acciones > summary:visible');   // spec 021, T06
// Spec 012, bloque R: el detalle de la oferta n.º `i` de las que tienen candidatura, de más a menos compatible.
const detalleDe = async (p, i) => {
  await p.selectOption('#orden', 'compatibles');
  await p.locator('#chips [data-estado="candidatura"]').click();
  await p.waitForTimeout(500);
  await p.locator('button.chevron').nth(i).click();
  await p.waitForTimeout(800);
};

// «Tu entrevista» (spec 016): los estados se fuerzan en la respuesta, con datos inventados; nada se guarda.
const PREGUNTA = (n, texto, mas = {}) => ({ n, texto, parte: 1, tipos: [], clave: `catalogo:${n}`,
  origen: 'catalogo', respondida: false, hueco: null, experiencia_indice: null, ...mas });
const EN_CURSO = { estado: 'en_curso', sin_responder: 2, respuestas: [], dificiles: false, seguimiento: null,
  preguntas: [PREGUNTA(1, 'Cuéntame una vez en que algo salió mal en un turno de mucho trabajo y qué hiciste tú para arreglarlo.',
    { tipos: ['incómoda'], experiencia_indice: 0 }), PREGUNTA(2, '¿De qué trabajo tuyo estás más satisfecha?')] };
const HECHA = { estado: 'hecha', sin_responder: 0, preguntas: [], dificiles: false, seguimiento: 3, respuestas: [
  { id: 1, pregunta: 'Cuéntame una vez en que atendiste a una persona descontenta.', prefiere_no: false,
    respuesta: 'Una clienta esperaba desde hacía rato; me acerqué, le expliqué lo que pasaba y le ofrecí cambiarla de mesa.' },
  { id: 2, pregunta: '¿Qué harías distinto?', prefiere_no: true, respuesta: '' }] };
const SUGERIDA = { general: false, sugerencia: 'Podrías empezar por la situación: [qué pasaba en el turno y cuándo]. Después, qué hiciste tú: [tu parte, paso a paso]. Y cómo acabó: [qué resultado tuvo].' };
const entrevista = (datos) => async (ctx) => {
  await ctx.route('**/api/entrevista', (r) => (r.request().method() === 'GET' ? r.fulfill({ json: datos }) : r.abort()));
  await ctx.route('**/api/entrevista/sugerencia', (r) => r.fulfill({ json: SUGERIDA }));
};
// Terminada con preguntas pendientes, y a medias con algo ya contestado (016, T18).
const PENDIENTES = { ...HECHA, sin_responder: 2, seguimiento: null, preguntas: EN_CURSO.preguntas };
const A_MEDIAS = { ...EN_CURSO, respuestas: HECHA.respuestas };
// Dictado de mentira: el navegador «oye» algo, sin micrófono.
const dictando = (datos) => async (ctx) => {
  await entrevista(datos)(ctx);
  await ctx.route('**/api/cuenta/consentimientos', (r) => r.fulfill({ json: [{ tipo: 'dictado_nube' }] }));
  await ctx.addInitScript(() => {
    window.SpeechRecognition = class {
      start() { setTimeout(() => { this.onspeechstart(); this.onresult({ results: [[{ transcript: 'aquel sábado la sala estaba llena y repartí las mesas' }]] }); }, 100); }
      stop() { this.onend(); }
    };
  });
};
// La entrevista tiene su página (spec 021, RF-21.16): ya no hay que abrir nada.
const abrirEntrevista = async (p) => { await p.waitForTimeout(800); };
const ENTREVISTA = '/entrevista';

// «Avísame» encendido (spec 021): el texto de la casilla, como el de `legal.AVISAME`.
const avisame = (ctx) => ctx.route('**/api/avisame', (r) => r.fulfill({ json: { version: '2026-12-23',
  texto: 'Quiero que Horma me escriba una vez, cuando se pueda comprar. He leído la política de privacidad.' } }));

// Uso por usuaria (spec 017): los estados se fuerzan en `/api/uso`, con datos inventados; nada se guarda.
const USO = (mas = {}, candidaturas = {}) => ({ plan: 'pase', aviso: null, margen: null, vuelve: null,
  puntuar_sola_agotado: false, en_lote: 0, puntuar_ahora: true, guardadas: null, compra: null, ...mas,
  candidaturas: { usadas: 12, total: 20, quedan: 8, paquete: 0, pase_hasta: '2027-01-07', pase_acabo: null, ...candidaturas } });
// Spec 019: los botones de compra, como los manda `GET /api/uso` con el cobro encendido.
const COMPRAR = (producto, texto) => ({ producto, texto, url: `/comprar/${producto}` });
const SIN_NADA = [COMPRAR('paquete', '5 candidaturas · 3,99 €'), COMPRAR('pase', 'Pase de 30 días · 12,99 €')];
const ANADIR = [COMPRAR('paquete', 'Añadir 5 candidaturas · 3,99 €')];
const uso = (datos) => async (ctx) => ctx.route('**/api/uso', (r) => r.fulfill({ json: datos }));
const SIN_PLAN = USO({ plan: 'gratuito', aviso: 'sin_plan', puntuar_ahora: false, compra: SIN_NADA }, { usadas: 0, total: 0, quedan: 0, pase_hasta: null, pase_acabo: '2027-01-07' });
const DIA = USO({ aviso: 'dia', margen: 'dia', vuelve: '2026-12-11', puntuar_ahora: false });
// La primera candidatura del tablero, en espera o guardada.
const enEspera = (datos, espera) => async (ctx) => {
  await uso(datos)(ctx);
  await ctx.route('**/api/candidaturas', async (r) => {
    const respuesta = await r.fetch();
    const tablero = await respuesta.json();
    const primera = tablero.columnas.flatMap((c) => c.candidaturas)[0];
    if (primera) Object.assign(primera, { estado: 'borrador', preparacion: 'en_espera', espera });
    await r.fulfill({ response: respuesta, json: tablero });
  });
};
// Las ofertas inventadas ya tienen candidatura: se le quita a la primera para ver «Preparar candidatura» en su detalle.
const ofertaSinCandidatura = (datos) => async (ctx) => {
  await uso(datos)(ctx);
  await ctx.route('**/api/recomendaciones', async (r) => {
    const respuesta = await r.fetch();
    const lista = await respuesta.json();
    lista.recomendaciones = lista.recomendaciones.slice(0, 1).map((o) => ({ ...o, candidatura: null, sin_puntuar: false }));
    await r.fulfill({ response: respuesta, json: lista });
  });
};
const abrirCitas = async (p) => { await pulsar('summary:has-text("Ver las citas")')(p); };

// La pregunta tras leer una subida (spec 015, RF-15.37): la respuesta se fuerza y nada se sube ni se guarda.
const LINEAS = ['Estado civil: soltera', 'Voluntaria en la parroquia de mi barrio desde 2018, acompañando a personas mayores que viven solas'];
const pregunta = (n, lineas, cambiadas = []) => ({
  preparar: (ctx) => ctx.route('**/api/cv/lote', (r) => r.fulfill({ json: { repetidos: [], fallidos: [], dudosos: [], perfil: null,
    subidos: Array.from({ length: n }, (_, i) => ({ id: i + 1, nombre: `cv-${i}`, clase: 'fuente', indice: i, lineas_quitadas: i ? [] : lineas,
      nombres_cambiados: i ? [] : cambiadas })) } })),
  accion: async (p) => {
    await p.locator('#archivo-doc').setInputFiles(Array.from({ length: n }, (_, i) => ({
      name: `curriculum-ana-prueba-hosteleria-${2026 - i}.pdf`, mimeType: 'application/pdf', buffer: Buffer.from('%PDF') })));
    await p.waitForSelector('#guardar-original');
    await p.waitForTimeout(500);
  },
  ventana: true,
});

// Voluntariados (spec 015, T47): el dato de Perfil, con las secciones desplegadas, y su ventana.
const CAMBIADAS = ['Voluntaria en la Parroquia San Juan, 2019-2021, reparto de alimentos'];
const desplegar = async (p) => {
  await p.evaluate(() => document.querySelectorAll('#perfil details').forEach((x) => { x.open = true; }));
  await p.locator('.entidad').first().scrollIntoViewIfNeeded();
};
const ventanaNombre = async (p) => { await desplegar(p); await pulsar('button:has-text("Poner el nombre")')(p); };

// Lo que faltaba (spec 020, T01): Perfil sin CV, las esperas con barra de avance y los errores, en la respuesta.
const responde = (ruta, json, status = 200) => async (ctx) => {
  await ctx.route(ruta, (r) => (r.request().method() === 'GET' ? r.fulfill({ status, json }) : r.abort()));
};
const varias = (...preparar) => async (ctx) => { for (const f of preparar) await f(ctx); };
// Alertas de empleo (spec 011, bloque I): el estado y las ofertas se fuerzan en la respuesta, con datos inventados.
const ALERTAS = (mas = {}) => ({ direccion: 'ana.prueba.x7k2@hormajobs.com', correo: 'persona.de.prueba@ejemplo.test',
  portales: { indeed: { ultima: null, nueva: false }, linkedin: { ultima: null, nueva: false },
    infojobs: { ultima: null, nueva: false } }, ...mas });
const alertas = (mas) => responde('**/api/alertas', ALERTAS(mas));
const LLEGA = { portales: { ...ALERTAS().portales, indeed: { ultima: '2026-12-30T08:00:00Z', nueva: true } } };
// Las primeras recomendaciones pasan a ser de alerta: con enlace, sin él y la del catálogo que llegó también por alerta.
const DE_ALERTA = {
  enlace: { alerta_portal: 'indeed', resumen_de_alerta: true, sin_texto_completo: true, candidatura: null,
    url: 'https://es.indeed.com/viewjob?jk=0123456789abcdef' },
  sin_enlace: { alerta_portal: 'infojobs', resumen_de_alerta: true, sin_texto_completo: true, candidatura: null,
    url: null },
  cruzada: { alerta_portal: 'linkedin', resumen_de_alerta: false, candidatura: null },
};
const ofertasDeAlerta = (solo) => async (ctx) => {
  await ctx.route('**/api/recomendaciones', async (r) => {
    const respuesta = await r.fetch();
    const datos = await respuesta.json();
    const nombres = solo ? [solo] : Object.keys(DE_ALERTA);
    const deAlerta = nombres.map((n, i) => ({ ...datos.recomendaciones[i], ...DE_ALERTA[n] }));
    datos.recomendaciones = solo ? deAlerta : [...deAlerta, ...datos.recomendaciones.slice(deAlerta.length)];
    await r.fulfill({ response: respuesta, json: datos });
  });
};
const pideElTexto = async (ctx) => ctx.route('**/api/candidaturas', (r) => (r.request().method() === 'POST'
  ? r.fulfill({ json: { pedir_texto: 'La alerta solo trae un resumen de la oferta. Pega el texto entero, o sigue con lo que hay.' } })
  : r.continue()));
// La primera tarjeta puede venir ya abierta: solo se pulsa si está cerrada.
const abrirDetalle = async (p) => {
  const cerrada = p.locator('button.chevron[aria-expanded="false"]:visible');
  if (await cerrada.count() === await p.locator('button.chevron:visible').count()) await cerrada.first().click();
  await p.waitForTimeout(800);
};
const soloAlertas = async (p) => {
  await pulsar('#abrir-filtros')(p);
  await p.locator('#ver-alertas').scrollIntoViewIfNeeded();
  await p.check('#ver-alertas');
  await p.waitForTimeout(500);
};
const PANTALLAS_ALERTAS = [
  ['alertas-sin-correo', '/alertas-de-empleo', { preparar: alertas({ direccion: null, correo: null }) }],
  ['alertas-sin-direccion', '/alertas-de-empleo', { preparar: alertas({ direccion: null }) }],
  ['alertas-indeed', '/alertas-de-empleo', { preparar: alertas() }],
  ['alertas-llega', '/alertas-de-empleo', { preparar: alertas(LLEGA) }],
  ['alertas-linkedin', '/alertas-de-empleo', { preparar: alertas(), accion: pulsar('#portal-linkedin') }],
  ['alertas-infojobs', '/alertas-de-empleo', { preparar: alertas(), accion: pulsar('#portal-infojobs') }],
  ['ofertas-alerta', '/ofertas', { preparar: ofertasDeAlerta(), accion: async (p) => {
    await soloAlertas(p);
    await pulsar('#cerrar-filtros')(p);
  } }],
  ['ofertas-alerta-filtro', '/ofertas', { preparar: ofertasDeAlerta(), ventana: true, accion: soloAlertas }],
  ['ofertas-alerta-enlace', '/ofertas', { preparar: ofertasDeAlerta('enlace'), accion: abrirDetalle }],
  ['ofertas-alerta-sin-enlace', '/ofertas', { preparar: ofertasDeAlerta('sin_enlace'), accion: abrirDetalle }],
  ['ofertas-alerta-cruzada', '/ofertas', { preparar: ofertasDeAlerta('cruzada'), accion: abrirDetalle }],
  ['ofertas-alerta-pide-texto', '/ofertas', { preparar: varias(uso(USO()), ofertasDeAlerta('sin_enlace'), pideElTexto), ventana: true,
    accion: async (p) => {
      await abrirDetalle(p);
      await pulsar('button:has-text("Preparar candidatura"):visible')(p);
      await pulsar('dialog.ventana-carta button >> nth=0')(p);
    } }],
];
// «Tus compras» y desistir (spec 019, RF-19.14 y 19.15), con datos inventados: nada se guarda ni se devuelve.
const REF_PASE = '11111111-1111-4111-8111-111111111111';
const REF_PAQUETE = '22222222-2222-4222-8222-222222222222';
const COMPRA = (ref, titulo, precio, mas = {}) => ({ ref, titulo, fecha: '2026-12-29T17:30:00+01:00', precio, estado: 'Pagada',
  factura_url: 'https://factura.stripe.test/in_ejemplo', desistir_url: `/cuenta/desistir/${ref}`, sin_devolucion: null, ...mas });
const COMPRAS = [COMPRA(REF_PASE, 'Pase de 30 días', '12,99 €'),
  COMPRA(REF_PAQUETE, '5 candidaturas', '3,99 €', { desistir_url: null,
    sin_devolucion: 'Has usado todas las candidaturas de esta compra: no hay nada que devolver.' }),
  COMPRA('33333333-3333-4333-8333-333333333333', '5 candidaturas', '3,99 €', { desistir_url: null,
    estado: 'Desistida · devueltos 2,40 €' })];
const DESISTIR_PASE = { producto: 'pase', usadas: 3, total: 20, devuelve: '11,05 €',
  texto: 'Has usado 3 de las 20 candidaturas de este pase. Te devolvemos 11,05 €. Tu pase acaba ahora; todo lo que has hecho sigue aquí.' };
const DESISTIR_PAQUETE = { producto: 'paquete', usadas: 2, total: 5, devuelve: '2,40 €',
  texto: 'Has usado 2 de las 5 candidaturas de este paquete. Te devolvemos 2,40 €. Las 3 que te quedan de este paquete se quitan.' };
const desistiendo = (ref, datos) => async (ctx) => {
  await ctx.route(`**/api/compras/${ref}/desistir`, (r) => r.fulfill({ json: r.request().method() === 'GET' ? datos
    : { mensaje: `Has desistido. Te devolvemos ${datos.devuelve}: el banco puede tardar unos días en mostrarlo. Te hemos enviado el acuse por correo.` } }));
};
const SIN_CV = { perfil: null, construyendo: false, aplazado: false, error: null, cv_maestro: null, creado_en: null };
const FALLO = { detail: 'No se pudo completar la acción. Vuelve a intentarlo en unos minutos.' };

// Fuerza la respuesta del detalle de una candidatura (GET), con datos inventados: nada se guarda.
const candidaturaForzada = (cambiar) => async (ctx) => {
  await ctx.route(/\/api\/candidaturas\/\d+$/, async (r) => {
    const respuesta = await r.fetch();
    const datos = await respuesta.json();
    cambiar(datos);
    await r.fulfill({ response: respuesta, json: datos });
  });
};

// El estado del envío (011), forzado en la respuesta: nada se guarda.
const envioForzado = (cambios) => async (ctx) => ctx.route('**/api/envio', async (r) => {
  const resp = await r.fetch();
  await r.fulfill({ response: resp, json: { ...(await resp.json()), ...cambios } });
});

// «Correo con tus ofertas nuevas» (spec 015, T25): los estados se fuerzan sobre la respuesta real; nada se guarda.
const correoOfertas = (cambios) => async (ctx) => ctx.route('**/api/cuenta/correo-ofertas', async (r) => {
  const respuesta = await r.fetch();
  await r.fulfill({ response: respuesta, json: { ...(await respuesta.json()), ...cambios } });
});
const verCorreo = async (p) => { await p.locator('#t-correo').evaluate((e) => e.parentElement.scrollIntoView()); await p.waitForTimeout(300); };
const CON_CORREO = { correo: 'ana.prueba@ejemplo.test', rebotado: false };

const pantallas = (candidatura) => [
  ['uso-pase', '/candidaturas', { preparar: uso(USO()) }],
  ['uso-pocas', '/candidaturas', { preparar: uso(USO({ aviso: 'quedan_pocas' }, { usadas: 16, quedan: 4 })) }],
  ['uso-agotadas', '/candidaturas', { preparar: uso(USO({ aviso: 'agotadas', compra: ANADIR }, { usadas: 20, quedan: 0 })) }],
  ['uso-paquete', '/candidaturas', { preparar: uso(USO({}, { paquete: 3, quedan: 11 })) }],
  ['uso-gratuito', '/candidaturas', { preparar: uso(SIN_PLAN) }],
  ['uso-canje', '/candidaturas', { preparar: uso(SIN_PLAN), accion: pulsar('#uso button:has-text("Tengo un código")') }],
  ['uso-en-espera', '/candidaturas', { preparar: enEspera(DIA, 'manana') }],
  ['uso-guardadas', '/candidaturas', { preparar: enEspera(USO({ guardadas: { total: 4, abiertas: 3 } }), 'guardada') }],
  ['uso-ofertas-dia', '/ofertas', { preparar: ofertaSinCandidatura(DIA) }],
  ['uso-ofertas-gratuito', '/ofertas', { preparar: ofertaSinCandidatura(SIN_PLAN), accion: pulsar('button:has-text("Preparar candidatura"):visible') }],
  ['uso-perfil-dia', '/perfil', { preparar: uso(DIA) }],
  ['uso-ofertas-agotadas', '/ofertas',
    { preparar: ofertaSinCandidatura(USO({ aviso: 'agotadas', compra: ANADIR }, { usadas: 20, quedan: 0 })) }],
  ['comprar-pase', '/comprar/pase'],
  ['comprar-pase-marcadas', '/comprar/pase', { accion: async (p) => {
    await p.check('#empezar-ya');
    await p.check('#sabe');
  } }],
  ['comprar-paquete', '/comprar/paquete'],
  // La vuelta de Stripe (RF-19.8), con lo que respondería `GET /api/compras/{ref}`.
  ...[['pagada', 'Ya tienes tu pase: 20 candidaturas hasta el 7 de enero.'],
    ['confirmando', 'Estamos confirmando tu pago…'], ['no_cobrado', 'No se ha cobrado nada.']]
    .map(([estado, mensaje]) => [`comprar-hecho-${estado.replace('_', '-')}`, '/comprar/hecho?compra=x',
      { preparar: responde('**/api/compras/x*', { estado, mensaje }) }]),
  ['cuenta-compras', '/cuenta', { preparar: responde('**/api/compras', COMPRAS) }],
  ['desistir-pase', `/cuenta/desistir/${REF_PASE}`, { preparar: desistiendo(REF_PASE, DESISTIR_PASE) }],
  ['desistir-paquete', `/cuenta/desistir/${REF_PAQUETE}`, { preparar: desistiendo(REF_PAQUETE, DESISTIR_PAQUETE) }],
  ['desistir-hecho', `/cuenta/desistir/${REF_PASE}`, { preparar: desistiendo(REF_PASE, DESISTIR_PASE),
    accion: pulsar('#confirmar') }],
  ['cuenta-borrar-compras', '/cuenta', { preparar: varias(responde('**/api/compras', COMPRAS), responde('**/api/cuenta/baja', { pierdes: 'Si borras tu cuenta, pierdes tu pase, activo hasta el 7 de enero, y las 3 candidaturas que te quedan del paquete. Si compraste hace menos de 14 días, puedes desistir antes en «Tus compras».' })),
    accion: pulsar('#borrar') }],
  ['candidatura-ejemplo', '/candidaturas/ejemplo?ejemplo'],
  ['candidatura-ejemplo-citas', '/candidaturas/ejemplo?ejemplo', { accion: abrirCitas }],
  ['perfil-sin-cv', '/perfil', { preparar: responde('**/api/perfil', SIN_CV) }],
  ['perfil-leyendo', '/perfil', { preparar: responde('**/api/perfil', { ...SIN_CV, construyendo: true }) }],
  ['perfil-error-lectura', '/perfil', { preparar: responde('**/api/perfil', { ...SIN_CV, error: 'el archivo no tiene texto' }) }],
  ['perfil-error', '/perfil', { preparar: responde('**/api/perfil', FALLO, 500) }],
  ['ofertas-error', '/ofertas', { preparar: responde('**/api/recomendaciones', FALLO, 500) }],
  ['ofertas-calculando', '/ofertas', { preparar: async (ctx) => {
    await ctx.route('**/api/recomendar', (r) => r.fulfill({ json: { tarea_id: 1, motivo: null } }));
    await ctx.route('**/api/tareas/1', (r) => r.fulfill({ json: { estado: 'en_curso', progreso: 40 } }));
  } }],
  ['ofertas-vacia-con-candidatura', '/ofertas', { preparar: async (ctx) => {
    await ctx.route('**/api/recomendaciones', async (r) => {   // solo quedan las que tienen candidatura
      const respuesta = await r.fetch();
      const datos = await respuesta.json();
      datos.recomendaciones = datos.recomendaciones.filter((o) => o.candidatura);
      await r.fulfill({ response: respuesta, json: datos });
    });
  } }],
  ['entrevista-sin-empezar', ENTREVISTA, { accion: abrirEntrevista }],
  ['entrevista-en-curso', ENTREVISTA, { preparar: entrevista(EN_CURSO), accion: abrirEntrevista }],
  ['entrevista-sugerencia', ENTREVISTA, { preparar: entrevista(EN_CURSO), accion: async (p) => { await abrirEntrevista(p); await pulsar('button:has-text("Dame una orientación")')(p); } }],
  ['entrevista-hecha', ENTREVISTA, { preparar: entrevista(HECHA), accion: abrirEntrevista }],
  ['entrevista-pendientes', ENTREVISTA, { preparar: entrevista(PENDIENTES), accion: abrirEntrevista }],
  ['entrevista-a-medias', ENTREVISTA, { preparar: entrevista(A_MEDIAS), accion: abrirEntrevista }],
  ['entrevista-preparando', ENTREVISTA, { preparar: entrevista({ ...HECHA, estado: 'preparando', respuestas: [], seguimiento: null }), accion: abrirEntrevista }],
  ['entrevista-no-carga', ENTREVISTA, { preparar: (ctx) => ctx.route('**/api/entrevista', (r) => r.fulfill({ status: 500, json: { detail: 'No se pudo cargar tu entrevista.' } })), accion: abrirEntrevista }],
  // El guardado falla porque las capturas no dejan escribir: mensaje, «Reintentar» y lo escrito sigue ahí.
  ['entrevista-fallo-guardar', ENTREVISTA, { preparar: entrevista(A_MEDIAS), accion: async (p) => { await abrirEntrevista(p); await p.locator('.entrevista-pregunta textarea').fill('x'.repeat(4600)); await pulsar('button[aria-label="Guardar y seguir"]')(p); } }],
  ['entrevista-dictando', ENTREVISTA, { preparar: dictando(EN_CURSO), accion: async (p) => { await abrirEntrevista(p); await p.locator('#entrevista button[aria-label="Dictar"]').first().click(); await p.waitForTimeout(500); } }],
  ['entrevista-contar', ENTREVISTA, { preparar: entrevista(HECHA), accion: async (p) => { await abrirEntrevista(p); await pulsar('button:has-text("Contar algo más")')(p); } }],
  // RF-20.11 y 20.12 (D-425): «Ideas para medirlo» y el motivo junto al dato salen desde «Por hacer».
  ['perfil-ideas-logros', '/perfil', { accion: async (p) => { await pulsar('#ver-demas')(p); await pulsar('button:has-text("Ideas para medir"):visible')(p); } }],
  ['perfil-motivo', '/perfil', { accion: async (p) => { await pulsar('#ver-demas')(p); await pulsar('.aviso-accion:has(button:has-text("Ideas para medir")) button:has-text("Corregir")')(p); } }],
  ['perfil-motivo-hueco', '/perfil', { accion: async (p) => { await pulsar('.aviso-accion button:has-text("Añadir")')(p); await pulsar('button:has-text("Un empleo")')(p); } }],
  // La cuenta de prueba ya la vio y saltaría a Ofertas: se le dice que la tiene pendiente.
  ['politica-nueva', '/politica-nueva', { preparar: (ctx) => ctx.route('**/api/yo', async (r) => {
    const resp = await r.fetch();
    await r.fulfill({ response: resp, json: { ...(await resp.json()), politica_pendiente: true } });
  }) }],
  // Spec 019, T05: las condiciones sin la parte del pago (sin sesión) y con ella, y «lo que cambia» de las dos.
  ['condiciones', '/condiciones', { anonima: true }],
  ['condiciones-pago', '/condiciones'],
  ['condiciones-nuevas', '/politica-nueva', { preparar: (ctx) => ctx.route('**/api/yo', async (r) => {
    const resp = await r.fetch();
    await r.fulfill({ response: resp, json: { ...(await resp.json()), condiciones_pendientes: true } });
  }) }],
  ['portada', '/', { anonima: true }],
  // Spec 021, T11: «Avísame» se fuerza en la respuesta (la copia lo tiene apagado) y las páginas de los enlaces del correo.
  ['portada-avisame', '/', { anonima: true, preparar: avisame, accion: pulsar('#avisame-pase') }],
  ['portada-avisame-error', '/', { anonima: true, preparar: avisame, accion: async (p) => { await pulsar('#avisame-paquete')(p);
    await p.fill('#avisame-correo', 'persona@ejemplo.test'); await pulsar('#avisame-form button[type=submit]')(p); } }],
  ['aviso-confirmar', '/aviso#confirmar=ficha-de-prueba', { anonima: true }],
  ['aviso-borrar', '/aviso#borrar=ficha-de-prueba', { anonima: true }],
  // Spec 019, T15: la baja del aviso de fin de pase; la respuesta se fuerza y nada se guarda.
  ['aviso-fin-pase-baja', '/aviso#fin-pase=ficha-de-prueba', { anonima: true, preparar: (ctx) => ctx.route('**/api/avisos/fin-pase/baja**',
    (r) => r.fulfill({ json: { mensaje: 'Hecho: no te avisaremos cuando se acabe tu pase.' } })) }],
  ['correo-ofertas-apagado', '/configuracion', { ventana: true, accion: verCorreo, preparar: correoOfertas({ ...CON_CORREO, frecuencia: 'nunca' }) }],
  ['correo-ofertas-activar', '/configuracion', { ventana: true, preparar: correoOfertas({ ...CON_CORREO, frecuencia: 'nunca' }),
    accion: async (p) => { await verCorreo(p); await pulsar('#correo-ofertas button:has-text("Activar")')(p); await verCorreo(p); } }],
  ['correo-ofertas-semanal', '/configuracion', { ventana: true, accion: verCorreo, preparar: correoOfertas({ ...CON_CORREO, frecuencia: 'semanal' }) }],
  ['correo-ofertas-sin-correo', '/configuracion', { ventana: true, accion: verCorreo, preparar: correoOfertas({ frecuencia: 'nunca', correo: null, rebotado: false }) }],
  ['correo-ofertas-rebote', '/configuracion', { ventana: true, accion: verCorreo, preparar: correoOfertas({ ...CON_CORREO, frecuencia: 'nunca', rebotado: true }) }],
  ['correo-ofertas-baja', '/aviso#ofertas=ficha-de-prueba', { anonima: true, preparar: (ctx) => ctx.route('**/api/correo-ofertas/baja**',
    (r) => r.fulfill({ json: { mensaje: 'Ya no te enviamos ofertas por correo. Puedes volver a activarlo en Cuenta.' } })) }],
  ['perfil', '/perfil'],
  // Las pestañas de Perfil (spec 021, RF-21.17 a 21.20); `perfil` es la primera, con «Por hacer» arriba.
  ['perfil-las-demas', '/perfil', { accion: pulsar('#ver-demas') }],
  ['perfil-sin-cv-abierto', '/perfil', { preparar: responde('**/api/perfil', SIN_CV), accion: pulsar('#sube-cv summary') }],
  // Más de 5 archivos: no se sube ninguno y el aviso dice el límite (RF-10.18b).
  ['perfil-sin-cv-limite', '/perfil', { preparar: responde('**/api/perfil', SIN_CV), accion: (p) => p.setInputFiles('#archivo',
    [1, 2, 3, 4, 5, 6].map((n) => ({ name: `cv-${n}.md`, mimeType: 'text/markdown', buffer: Buffer.from('cv') }))) }],
  ['perfil-documentos', '/perfil/documentos'],
  ['perfil-documentos-mas', '/perfil/documentos', { accion: pulsar('#cvs-subidos summary:has-text("Más")') }],
  ['perfil-como-escribes', '/perfil/como-escribes'],
  ['perfil-ver-cv', '/perfil/documentos', { accion: pulsar('#cvs-subidos button:has-text("Ver")'), ventana: true }],
  ['perfil-pregunta-original', '/perfil/documentos', pregunta(1, [])],
  ['perfil-pregunta-alerta', '/perfil/documentos', pregunta(1, LINEAS)],
  ['perfil-pregunta-varios', '/perfil/documentos', pregunta(2, LINEAS)],
  ['perfil-aviso-entidad', '/perfil/documentos', pregunta(1, LINEAS, CAMBIADAS)],
  ['perfil-entidad', '/perfil', { accion: desplegar }],
  ['perfil-entidad-ventana', '/perfil', { accion: ventanaNombre, ventana: true }],
  ['perfil-borrar-original', '/perfil/documentos', { accion: async (p) => { await pulsar('#cvs-subidos summary:has-text("Más")')(p); await pulsar('#cvs-subidos button:has-text("Borrar el original")')(p); } }],
  ['perfil-ver-sin-original', '/perfil/documentos', { preparar: async (ctx) => {
    await ctx.route('**/api/cv', (r) => r.fulfill({ json: [{ id: 1, nombre: 'Currículum sin archivo', nombre_original: 'cv.pdf', tipo: 'pdf', clase: 'fuente',
      tamano: 24000, creado_en: '2026-12-12T10:00:00', escrito_por_ella: false, tiene_original: false, original_legible: false }] }));
    await ctx.route('**/api/cv/1/texto', (r) => r.fulfill({ json: { aviso: 'Esto es el texto que Horma ha leído; no guardamos tu archivo.',
      texto: '## Experiencia\nCamarera de sala y barra en Bar Sol, 2020-2023' } }));
  }, accion: pulsar('#cvs-subidos button:has-text("Ver")'), ventana: true }],
  ['ofertas', '/ofertas'],
  ['ofertas-aviso', '/ofertas', { aviso: true }],
  // Spec 017, T24 (RF-17.43): con ofertas en un lote, su texto bajo la lista; el uso se fuerza en la respuesta.
  ['ofertas-en-lote', '/ofertas', { preparar: uso(USO({ en_lote: 26 })) }],
  ['ofertas-en-lote-una', '/ofertas', { preparar: uso(USO({ en_lote: 1 })) }],
  // Spec 012, bloque R (T33 y T34): título del porqué según el veredicto y «También pide…»; la última oferta, de otro puesto.
  ['ofertas-detalle-recomendada', '/ofertas', { accion: async (p) => { await detalleDe(p, 0); } }],
  ['ofertas-detalle-no-recomendada', '/ofertas', { accion: async (p) => { await detalleDe(p, 3); } }],
  ['ofertas-detalle-fuera-de-lo-que-buscas', '/ofertas', { accion: async (p) => { await p.locator('button.chevron').last().click(); await p.waitForTimeout(800); } }],
  ['ofertas-corregir', '/ofertas', { aviso: true, accion: async (p) => { await abrirConCandidatura(p); await abrirMas(p); await pulsar('button:has-text("Corregir explicación"):visible')(p); } }],
  ['ofertas-con-candidatura', '/ofertas', { aviso: true, accion: async (p) => { await p.locator('#chips [data-estado="candidatura"]').click(); await p.waitForTimeout(800); } }],
  ['ofertas-mias-primero', '/ofertas', { aviso: true, accion: async (p) => { await p.selectOption('#orden', 'propias'); await p.locator('#chips [data-estado="candidatura"]').click(); await p.waitForTimeout(800); } }],
  // Spec 021, T05: el panel «Filtros» cerrado por secciones y con todas abiertas, y un filtro puesto a la vista.
  ['ofertas-que-buscas', '/ofertas', { accion: pulsar('#abrir-filtros'), ventana: true }],
  ['ofertas-filtros-abiertos', '/ofertas', { ventana: true, accion: async (p) => { await pulsar('#abrir-filtros')(p);
    await p.evaluate(() => document.querySelectorAll('.seccion-filtros').forEach((x) => { x.open = true; })); await p.waitForTimeout(500); } }],
  ['ofertas-filtro-puesto', '/ofertas', { accion: async (p) => { await pulsar('#abrir-filtros')(p); await p.locator('#ver-propias').check(); await pulsar('#cerrar-filtros')(p); } }],
  ['ofertas-anadir', '/ofertas', { accion: pulsar('#abrir-anadir'), ventana: true }],
  ['ofertas-envio-boton', '/ofertas', { accion: async (p) => { await abrirConCandidatura(p); await abrirMas(p); } }],
  // Spec 021, T06: la pregunta de la carta al preparar (RF-21.31) y la pestaña «Por texto» de «Añadir oferta».
  ['ofertas-preparar-carta', '/ofertas', { preparar: ofertaSinCandidatura(USO()), accion: pulsar('button:has-text("Preparar candidatura"):visible'), ventana: true }],
  ['ofertas-anadir-texto', '/ofertas', { accion: async (p) => { await pulsar('#abrir-anadir')(p); await pulsar('#pestana-texto')(p); }, ventana: true }],
  ['ofertas-envio-ventana', '/ofertas', { accion: async (p) => { await abrirConCandidatura(p); await abrirMas(p); await pulsar('button:has-text("Envíala por mí"):visible')(p); }, ventana: true }],
  ['candidaturas', '/candidaturas'],
  ['candidaturas-registro', '/candidaturas', { accion: pulsar('#lista summary:has-text("Ver el registro")') }],
  ['candidaturas-parar', '/candidaturas', { accion: pulsar('#lista summary:has-text("Parar")') }],
  ['candidaturas-retirar', '/candidaturas', { accion: pulsar('#lista summary:has-text("Retirar")') }],
  ['candidaturas-chip', '/candidaturas', { accion: pulsar('#chips button:has-text("Enviadas")') }],
  ['candidatura', `/candidaturas/${candidatura}`],
  // La primera de las cuatro candidaturas: la enviada de prueba, con un correo de la empresa en su historial.
  ['candidatura-historial', `/candidaturas/${candidatura - 3}`, { accion: pulsar('summary:has-text("Historial")') }],
  ['candidatura-editar', `/candidaturas/${candidatura}`, { accion: pulsar('button:has-text("Editar")') }],
  ['candidatura-releer', `/candidaturas/${candidatura}`, { editada: true }],
  ['candidatura-borrar', `/candidaturas/${candidatura}`, { accion: pulsar('button:has-text("Borrar esta")') }],
  // S11 (#26): «Dato dudoso» en una sola tarjeta y la vista previa tras aprobar; el estado y los avisos se fuerzan en la respuesta.
  ['candidatura-dudoso', `/candidaturas/${candidatura}`, { preparar: candidaturaForzada((d) => {
    d.avisos = [...(d.avisos || []).filter((x) => x.tipo !== 'dudoso'),
      { tipo: 'dudoso', documento: 'cv', frase: 'Dirigí un equipo de 12 personas durante tres años', mensaje: 'Este dato no aparece igual en tu perfil: compruébalo antes de enviarlo.' },
      { tipo: 'dudoso', documento: 'carta', frase: 'Aumenté las ventas un 40 % en un año', mensaje: 'Este dato no aparece igual en tu perfil: compruébalo antes de enviarlo.' }];
  }) }],
  ['candidatura-aprobada', `/candidaturas/${candidatura}`, { preparar: candidaturaForzada((d) => { d.estado = 'aprobada'; }) }],
  ['cuenta', '/cuenta'],
  ['cuenta-oscuro-puesto', '/cuenta', { accion: pulsar('.menu-pie button.tema') }],
  // Spec 021, T04: el correo de la sesión, la página «Envío automático» y los ajustes de Entrevista.
  ['cuenta-correo', '/cuenta', { preparar: (ctx) => ctx.route('**/api/yo', async (r) => {
    const resp = await r.fetch();
    await r.fulfill({ response: resp, json: { ...(await resp.json()), correo: 'persona.de.prueba@ejemplo.test' } });
  }) }],
  ['envio-automatico', '/envio-automatico'],
  ['envio-automatico-apagado', '/envio-automatico', { preparar: envioForzado({ activo: false, consentido: false }) }],
  ['envio-automatico-ventana', '/envio-automatico', { preparar: envioForzado({ activo: false, consentido: false }),
    accion: pulsar('#envio-estado input[type=checkbox]'), ventana: true }],
  ['entrevista-ajustes', ENTREVISTA, { accion: pulsar('#ajustes-entrevista summary') }],
  ['ofertas-envio-cambiado', '/ofertas', { preparar: envioForzado({ activo: true, filtros_cambiados: true }) }],
  // Menú (spec 021, RF-21.10 a 21.15): a 320 px caben los cinco; al escribir en el móvil la barra se oculta.
  ['menu-estrecho', '/ofertas', { estrecho: true, ventana: true }],
  ['menu-escribiendo', '/candidaturas', { ventana: true, accion: async (p) => { await p.locator('#busqueda').focus(); await p.waitForTimeout(300); } }],
  // Lo que la 021 (T01) dejó sin mirar con la línea nueva: el aviso de dato quitado y la fila de una descartada.
  ['aviso-dato', '/perfil', { ventana: true, accion: async (p) => { await p.evaluate(() => mostrarAvisoDato()); await p.waitForTimeout(300); } }],
  ['ofertas-descartada', '/ofertas', { preparar: async (ctx) => { await ofertaSinCandidatura(DIA)(ctx); await ctx.route('**/api/descartes/*', (r) => r.fulfill({ status: 204, body: '' })); },
    accion: async (p) => { await abrirMas(p); await pulsar('button:has-text("Descartar"):visible')(p); } }],
  // Poca altura (RF-20.27): la cabecera no va fija; el desplazamiento deja ver que no se queda arriba.
  ['cabecera-poca-altura', '/ofertas', { alto: 450, ventana: true, accion: async (p) => { await p.evaluate(() => window.scrollTo(0, 300)); await p.waitForTimeout(300); } }],
  ['privacidad', '/privacidad', { anonima: true }],
  ['proveedores', '/proveedores', { anonima: true }],
  ['aviso-legal', '/aviso-legal', { anonima: true }],
  // «Tu cuenta se va a borrar»: el servidor solo la sirve a una cuenta en baja. Sin tocar la base, se sirve la página y la baja se simula.
  ['recuperar', '/recuperar', { anonima: true, preparar: async (ctx) => {
    await ctx.route(/\/recuperar$/, (r) => r.request().resourceType() === 'document'
      ? r.fulfill({ path: path.join(__dirname, '..', 'horma', 'web', 'static', 'recuperar.html'), contentType: 'text/html; charset=utf-8' })
      : r.fallback());
    await ctx.route('**/api/cuenta/baja', (r) => r.fulfill({ json: { cerrada: true, se_borra_el: '2027-01-29', csrf: 'prueba' } }));
  } }],
  ['admin-ingesta', '/ingesta'],
  ['admin-ingesta-datos', '/ingesta', { ventana: true, accion: async (p) => { await p.fill('#buscar-fuente', 'arbeitnow'); await p.locator('#t-fuentes').evaluate((e) => e.scrollIntoView()); await p.waitForTimeout(500); } }],
  ['admin-ingesta-excluidos', '/ingesta', { excluidos: true, ventana: true, accion: async (p) => { await p.locator('#t-exclusiones').scrollIntoViewIfNeeded(); await p.waitForTimeout(500); } }],
  ['admin-ingesta-vigia', '/ingesta', { vigia: true, ventana: true, accion: async (p) => { await p.locator('#t-vigia').scrollIntoViewIfNeeded(); await p.waitForTimeout(500); } }],
  ['admin-ingesta-permiso', '/ingesta', { permiso: true, ventana: true, accion: async (p) => { await p.getByRole('button', { name: 'Anotar permiso' }).first().click(); await p.waitForTimeout(500); } }],
  ['admin-catalogo', '/catalogo'],
  ['admin-costes', '/costes'],
  ['admin-costes-alerta', '/costes', { preparar: async (ctx) => ctx.route('**/api/costes', async (r) => {
    const respuesta = await r.fetch();
    const datos = await respuesta.json();
    datos.alertas = [{ tipo: 'tope_usuarias', valor: 2, umbral: 1, creada_en: '2026-12-10T09:00:00Z', correo_enviado: false }];
    datos.topes.avisos = ['Con el coste de ahora, 20 candidaturas y lo que Horma puntúa sola cuestan 9,40 USD por pase: más que el tope del pase (8 USD).'];
    await r.fulfill({ response: respuesta, json: datos });
  }) }],
  // Spec 017, bloque Y (RF-17.56): «Tus candidaturas, paso a paso», con la traza inventada de capturas_datos.py.
  ['admin-costes-traza', '/costes', { ventana: true, accion: async (p) => { await p.locator('#t-traza').scrollIntoViewIfNeeded(); await p.waitForTimeout(600); } }],
  ['admin-costes-traza-abierta', '/costes', { ventana: true, accion: async (p) => { await p.locator('#t-traza').scrollIntoViewIfNeeded(); await p.locator('#traza summary').first().click(); await p.locator('#traza summary').nth(3).click(); await p.waitForTimeout(600); } }],
  // «Avisar a quien lo pidió» (spec 021, T12): con la venta abierta, antes y después de la primera pulsación.
  ['admin-costes-venta', '/costes', { preparar: ventaAbierta, ventana: true, accion: async (p) => { await p.locator('#t-avisame').evaluate((e) => e.scrollIntoView()); await p.waitForTimeout(500); } }],
  ['admin-costes-venta-confirmar', '/costes', { preparar: ventaAbierta, ventana: true, accion: async (p) => { await pulsar('#avisar-venta')(p); await p.locator('#t-avisame').evaluate((e) => e.scrollIntoView()); await p.waitForTimeout(500); } }],
  ['admin-envios', '/envios'],
  ...PANTALLAS_ALERTAS,
];

(async () => {
  const { chromium } = playwright();
  fs.mkdirSync(salida, { recursive: true });
  let navegador, id, fichero;
  try {
    docker(['compose', 'run', '-d', '--rm', '--no-deps', '--name', COPIA, '-p', `127.0.0.1:${PUERTO}:8000`,
      // El cobro en «prueba» enseña a la cuenta (admin) la parte del pago de las condiciones (RF-19.21);
      // `CAPTURAS_COBRO=apagado` la quita. La responsable es siempre inventada: las capturas se comparten.
      '-e', 'HORMA_ADMINS=prueba-capturas', '-e', `HORMA_COBRO_MODO=${process.env.CAPTURAS_COBRO || 'prueba'}`,
      ...Object.entries(RESPONSABLE).flatMap(([k, v]) => ['-e', `HORMA_RESPONSABLE_${k.toUpperCase()}=${v}`]), 'api']);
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
        for (const [nombre, ruta, { anonima, accion, ventana, aviso, excluidos, permiso, vigia, preparar, editada, alto, estrecho } = {}] of pantallas(candidatura).filter(([n]) => elegida(n))) {
          if (estrecho && ancho > 900) continue;
          const ctx = await navegador.newContext({ viewport: { width: estrecho ? 320 : ancho, height: alto || 844 }, colorScheme: tema,
            isMobile: ancho < 900, hasTouch: ancho < 900, serviceWorkers: 'block' });
          // La única escritura que se deja pasar: la dirección de Horma de la cuenta de prueba (ventana de envío).
          await ctx.route('**/*', (r) => (r.request().method() === 'GET' || r.request().url().endsWith('/api/envio/direccion')
            ? r.continue() : r.abort()));
          // Al abrir «Ofertas», la pantalla pide puntuar (POST): se contesta aquí, sin encolar nada ni salir el aviso de red.
          await ctx.route('**/api/recomendar', (r) => r.fulfill({ json: { motivo: 'sin_pendientes', tarea_id: null } }));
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
          // «Volver a leer» (D-314) solo sale en un borrador editado: se fuerza en la respuesta, sin guardar nada.
          if (editada) await ctx.route(`**/api/candidaturas/${candidatura}`, async (r) => {
            const respuesta = await r.fetch();
            const datos = await respuesta.json();
            datos.como_lo_leeran.programas.con_cambios = true;
            await r.fulfill({ response: respuesta, json: datos });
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
              o.faltas = ['No dice el tipo de contrato', '12 EUR por hora: no podemos compararlo con tu sueldo mínimo'];
              o.salario = '12 EUR por hora';
            }
            const primera = datos.recomendaciones.filter((o) => !o.sin_puntuar && !o.candidatura && !o.descartada)
              .sort((a, b) => new Date(b.creada_en) - new Date(a.creada_en) || b.id - a.id)[0];
            if (primera) Object.assign(primera, { nota_usuaria: 40, veredicto: 'Poco compatible',
              correccion: { nota: 40, comentario: 'Piden carné de conducir y disponibilidad de fines de semana que no tengo.' } });
            await r.fulfill({ response: respuesta, json: datos });
          });
          if (preparar) await preparar(ctx);
          const p = await ctx.newPage();
          const archivo = `${nombre}-${ancho}-${tema}.png`;
          try {
            await p.goto(BASE + ruta, { waitUntil: 'load', timeout: 60000 });
            await p.waitForLoadState('networkidle', { timeout: 8000 }).catch(() => {});
            if (accion) await accion(p);
            if (process.env.AUDITORIA) {   // en lugar de la imagen, la auditoría de accesibilidad (tests/auditoria.js)
              const fallos = await require('./auditoria').auditar(p);
              console.log(fallos.length ? `FALLOS ${archivo}:\n  - ${[...new Set(fallos)].join('\n  - ')}` : `ok ${archivo}`);
              await ctx.close();
              continue;
            }
            const total = await p.evaluate(() => document.documentElement.scrollWidth);
            await p.screenshot({ path: path.join(salida, archivo), fullPage: !ventana });
            console.log(total > (estrecho ? 320 : ancho) ? `DESBORDA (${total} px)` : 'ok', archivo);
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
