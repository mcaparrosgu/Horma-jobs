// Todos los textos que lee la usuaria (RF-10.2e): estados, motivos, ayudas y avisos. Lo cargan todas las pantallas,
// también las de Admin, antes que comun.js. Vocabulario cerrado de RF-10.2: «compatibilidad», «Tu CV completo»,
// «Por resolver»… Nada de piezas internas ni de personas del equipo (RF-10.2d).

// Un solo estado por candidatura, que junta `estado` y `preparacion` (RF-10.7). La máquina interna no cambia.
const ESTADOS_VISIBLES = ["Preparando", "Por revisar", "Lista para enviar", "Enviada", "Entrevista", "Cerrada"];

function estadoVisible(estado, preparacion, espera) {
  if (estado === "borrador") {
    if (preparacion === "en_espera") return espera === "guardada" ? "Guardada" : "En espera";
    if (preparacion === "error") return "No se pudo preparar";
    if (preparacion === "lista" || preparacion === "pendiente_de_ti") return "Por revisar";
    return "Preparando";
  }
  if (estado === "aprobada") return "Lista para enviar";
  return { enviada: "Enviada", entrevista: "Entrevista", cerrada: "Cerrada" }[estado] || estado;
}

// Los chips de Candidaturas, en el orden de la lista (RF-21.40). Cada candidatura cae en uno solo.
const CHIPS_CANDIDATURAS = {
  toca: ["Te toca", "Te toca a ti"], marcha: ["En marcha", "En marcha"],
  enviadas: ["Enviadas", "Enviadas"], cerradas: ["Cerradas", "Cerradas"],
};

// «Te toca a ti» (RF-21.41): un envío parado (RF-11.10), por revisar, lista para enviar o sin preparar.
function chipDe(c, envioParado) {
  if (envioParado) return "toca";
  const visible = estadoVisible(c.estado, c.preparacion, c.espera);
  if (["Por revisar", "Lista para enviar", "No se pudo preparar"].includes(visible)) return "toca";
  if (["Enviada", "Entrevista"].includes(visible)) return "enviadas";
  return visible === "Cerrada" ? "cerradas" : "marcha";
}

// En cada tarjeta de «Te toca a ti», una frase y un botón (RF-21.41).
const TE_TOCA = {
  "Por revisar": ["Revisa el CV y la carta, y apruébalos.", "Revisar"],
  "Lista para enviar": ["Descarga tus documentos, envíala y márcala como enviada.", "Abrir"],
  "No se pudo preparar": ["No se pudo preparar. Inténtalo otra vez.", "Reintentar"],
  enCola: ["Está en la cola de envío. Si no quieres que salga, párala.", "Abrir"],
  parado: "Falta algo tuyo para que pueda salir.",
  piden: "La empresa te pide información. Mira su correo en tu bandeja y contéstale.",
};

// «Piden información» cae además en «Te toca» (RF-11.19b; D-441), hasta que la candidatura avance.
const pideInformacion = (c, envios) => ["aprobada", "enviada"].includes(c.estado)
  && envios.some((e) => e.respuesta === "piden_informacion" && !e.contestada);

const MOTIVOS_CIERRE = { rechazo: "Rechazo", descartada: "Descartada", retirada: "Retirada", contratada: "Contratada" };
const MOTIVOS_PREGUNTA = [["descartada", "La descarto yo"], ["retirada", "La retiro"]];

// Lo que la oferta pide y el perfil no tiene (RF-10.2c). «Hueco» queda para un periodo sin actividad.
const textoNoConsta = (requisito) => `La oferta pide ${requisito} y no consta en tu perfil`;
// Los huecos de una oferta, en una sola línea corta (RF-10.13): como mucho 5, cada uno recortado, y «y N más».
// «La oferta pide Python, SQL y AWS, y no constan en tu perfil». La lista entera va aparte, desplegable.
const MAX_HUECOS_LINEA = 5;
const MAX_LETRAS_HUECO = 48;
const corto = (t) => (t.length > MAX_LETRAS_HUECO ? `${t.slice(0, MAX_LETRAS_HUECO - 1).replace(/[\s,;(]+$/, "")}…` : t);
const textoNoConstaVarios = (requisitos) => {
  if (requisitos.length < 2) return requisitos.length ? textoNoConsta(corto(requisitos[0])) : "";
  const vistos = requisitos.slice(0, MAX_HUECOS_LINEA).map(corto);
  const resto = requisitos.length - vistos.length;
  const lista = resto > 0 ? `${vistos.join(", ")} y ${resto} más`
    : `${vistos.slice(0, -1).join(", ")} y ${vistos[vistos.length - 1]}`;
  return `La oferta pide ${lista}, y no constan en tu perfil`;
};

const TEXTOS = {
  ejemploAviso: "Esto es un ejemplo, con una persona y una oferta inventadas.",   // RF-17.16c
  citasTitulo: "De dónde sale cada línea",   // RF-17.16d
  citasVer: "Ver las citas",
  compatibilidad: "Número de 0 a 100 de lo bien que encajan tu experiencia y formación con lo que pide la oferta. Orienta, no decide. Despliega la fila para ver por qué.",
  sinCompatibilidad: "Sin compatibilidad",
  pideMenos: "Pide menos de lo que tienes",
  tambienPide: (requisito, aMedias) =>
    `También pide «${requisito}» y en tu perfil ${aMedias ? "no consta del todo" : "no consta"}. Puedes intentarlo.`,   // RF-12.40
  cuentaPropia: "Es trabajo por cuenta propia: facturas tú y tienes que estar de alta como autónomo.",
  sinPerfil: "Sube tu CV para ver qué ofertas encajan contigo",
  sinPerfilBoton: "Subir mi CV",
  // Al quitar un dato personal (RF-11.25): sale junto a lo que ella ve, sin ventana emergente.
  datoPersonalTitulo: "Hemos quitado un dato personal",
  datoPersonalMotivo: "Datos como la edad, el estado civil, los hijos o la salud no deben usarse para elegir a una persona: " +
    "lo prohíben la normativa de protección de datos y la de igualdad de trato. Por eso Horma no los guarda ni los comparte. " +
    "Si falta algo de tu experiencia, escríbelo sin ese dato.",
  datoPersonalCerrar: "Entendido",
  usasVacio: "Aún no lo sabemos.",
  evitasVacio: "Aún no lo sabemos: sube una carta tuya.",   // RF-10.14l
  // Explicaciones de cada bloque, dentro de su ayuda «?» (RF-10.14m)
  explicaciones: {
    perfil: "Con estos datos Horma escribe tus CV y cartas. Si corriges algo, Horma usa tu corrección; el CV que subiste no cambia. Cada dato dice de dónde sale. Al corregir, las compatibilidades y candidaturas que ya tenías se marcan como «desfasadas»: se hicieron con tus datos de antes.",
    estilo: "Horma escribe tus CV y cartas imitando cómo escribes. Esta guía sale de tus documentos; pesan más los que marcas «Lo escribí yo». Si la editas, manda lo tuyo.",
    ofertas: "Compatibilidad: un número de 0 a 100 de lo bien que encaja la oferta con tu perfil; orienta, no decide. «Sin compatibilidad»: la oferta aún no la tiene; Horma la calcula sola. Cambiar el orden o lo que se muestra no gasta nada. «Descartar» aparta una oferta sin borrarla. Despliega la fila para ver por qué.",
    entrevista: "Preguntas de recruiter que respondes por escrito o dictando. Horma usa lo que cuentas en tus CV y cartas.",
    candidaturas: "Tus candidaturas, por estado. Se crean desde Ofertas con «Preparar candidatura». Horma prepara el CV y la carta; tú los revisas, los apruebas y los envías.",
    candidatura: "Horma prepara el CV y la carta para esta oferta con lo que dice tu perfil; tú los revisas, los corriges, los apruebas y los envías.",
  },
  ideasBoton: "Ideas para medir mis logros",   // RF-13.4b y D-301
  ideasGenerales: "Ideas generales",   // D-315
  ideasDelPuesto: (empresa) => (empresa ? `Ideas para tu trabajo en ${empresa}` : "Ideas para este puesto"),
  ideasCargando: "Pensando en tu puesto…",
  ideasSinPuesto: "No hemos podido pensar ideas para este puesto ahora. Prueba con las generales.",
  ideasAviso: "Son preguntas para que te acuerdes. Escribe lo que sepas y pulsa «Añadir al CV»: se guarda en tu perfil y no tendrás que volver a contarlo. Si no sabes una cifra, déjala en blanco: Horma no inventa nada.",   // D-301
  ideasAnadir: "Añadir al CV",
  ideasGuardadas: (n) => (n === 1 ? "Guardada 1 respuesta en tu perfil." : `Guardadas ${n} respuestas en tu perfil.`),
  ideasNadaQueGuardar: "Escribe al menos una respuesta.",
  ideasRespuesta: "Tu respuesta",
  ejemplosCifras: "Un logro medible no tiene por qué ser de ventas: mesas o cubiertos por servicio, aforo, caja diaria, personas formadas, temporadas repetidas, ascensos, idiomas con los que atendías.",   // RF-10.14k
  preguntaTipoHueco: "¿Fue un empleo u otra cosa?",   // RF-10.14i
  resumenesPorCv: "Horma guarda el resumen de cada CV. Tu CV completo usa el del más reciente; al redactar un CV para una oferta, elige el que mejor encaja.",   // RF-10.14d
  // El archivo original (spec 015, RF-15.37 y 15.40). `pregunta` y `preguntaVarios` son el texto del
  // consentimiento: iguales que en `web/legal.py`.
  original: {
    titulo: "Tu archivo original",
    tituloVarios: "Tus archivos originales",
    alerta: (nombre) => `Hemos visto datos delicados en «${nombre}»`,
    quitados: "Los hemos quitado del texto: no llegan a la IA ni los guardamos. Si alguna línea hace falta, escríbela en tu perfil sin el dato delicado.",
    pregunta: "¿Guardamos tu archivo original? Irá cifrado, para que puedas verlo y descargarlo aquí. Puede llevar datos delicados (salud, discapacidad, creencias, una foto…): si pulsas «Guardar el original», consientes que los guardemos con él. Puedes borrarlo cuando quieras.",
    preguntaVarios: "¿Guardamos tus archivos originales? Irán cifrados, para que puedas verlos y descargarlos aquí. Pueden llevar datos delicados (salud, discapacidad, creencias, una foto…): si pulsas «Guardar los originales», consientes que los guardemos con ellos. Puedes borrarlos cuando quieras.",
    guardar: "Guardar el original",
    guardarVarios: "Guardar los originales",
    noGuardar: "No guardarlo",
    noGuardarVarios: "No guardarlos",
    guardado: "Original guardado.",
    guardados: "Originales guardados.",
    borrar: "Borrar el original",
    confirmarBorrar: "Borramos el archivo. El texto que Horma ha leído se queda.",
    borrado: "Original borrado.",
  },
  // Voluntariados (spec 015, RF-15.46 a 15.50)
  entidad: {
    sinNombre: "En tu CV sale «una entidad social» y la IA no ve el nombre.",
    conNombre: (n) => `En tu CV y tu carta sale «${n}». La IA no lo ve.`,
    poner: "Poner el nombre",
    cambiar: "Cambiar",
    quitar: "Quitar el nombre",
    campo: "Nombre de la entidad",
    falta: "Escribe el nombre de la entidad.",
    si: "Que salga el nombre",
    no: "Dejar «una entidad social»",
    escrito: "Hemos cambiado el nombre de la entidad por «una entidad social», porque puede revelar un dato delicado.",
    leido: (dato) => `Hemos cambiado el nombre de esta entidad por «una entidad social», porque puede revelar un dato delicado. Así lo lee la IA y así sale en tu CV. Si quieres que salga el nombre, ponlo en tu perfil, en ese ${dato}.`,
    enPdf: "En el PDF sale el nombre que pusiste.",
    sinAbrir: (n) => n === 1
      ? "No hemos podido abrir una copia enviada para comprobar si lleva el nombre: sigue guardada, cifrada."
      : `No hemos podido abrir ${n} copias enviadas para comprobar si llevan el nombre: siguen guardadas, cifradas.`,
  },
  maxLote: "Puedes subir hasta 5 archivos a la vez. Elige 5 o menos.",   // RF-10.18b
  actualizandoPerfil: "Actualizando tu perfil con los CV que quedan",   // tras borrar un CV (RF-10.14)
  leyendoArchivos: (n) => `Leyendo ${n} archivos`,   // RF-10.18h
  dudososSinResponder: (nombres) => `No se han guardado, porque no dijiste qué eran: ${nombres.join(", ")}.`,   // RF-10.18e
  preguntaLoteElegir: "Elige en cada documento si es un CV o una carta.",
  preguntaLote: "No sabemos si estos documentos son un CV o una carta. Dinos qué es cada uno.",   // RF-10.18e
  confirmarEliminarCv: "¿Eliminar este CV? Rehacemos tu perfil sin él. No se puede deshacer.",   // RF-10.14
  confirmarEliminarUltimoCv: "¿Eliminar tu único CV? Borramos tu perfil y vuelves a «Sube tu CV». No se puede deshacer.",   // RF-10.14
  confirmarEliminarCvConNombre: "¿Eliminar este CV? Rehacemos tu perfil sin él. También se borran el nombre que pusiste y las copias enviadas que lo llevan. No se puede deshacer.",   // RF-15.13
  confirmarEliminarUltimoCvConNombre: "¿Eliminar tu único CV? Borramos tu perfil y vuelves a «Sube tu CV». También se borran el nombre que pusiste y las copias enviadas que lo llevan. No se puede deshacer.",
  confirmarEliminarCarta: "¿Eliminar esta carta? No se puede deshacer.",
  cvEliminado: "CV eliminado.",
  ultimoCvEliminado: "CV eliminado. Se ha borrado tu perfil: sube un CV para crearlo de nuevo.",
  cartaEliminada: "Carta eliminada.",
  listaVaciaPorPuestos: "Ninguna oferta casa ahora con los puestos que marcaste. Desmarca alguno o añade una oferta.",   // RF-10.14q
  sinTextoCompleto: "Sin texto completo",
  extractoExplicado: "La fuente solo da un extracto. Léela entera en la web de origen.",
  leelaEnLaWeb: (empresa) => `Léela en la web de ${empresa || "origen"}.`,
  empleoPublico: "Empleo público",
  anadidaPorTi: "Añadida por ti",
  // Alertas de empleo (RF-11.36): la marca, el filtro y lo que la alerta no trae.
  portales: { indeed: "Indeed", infojobs: "InfoJobs", linkedin: "LinkedIn" },
  deAlerta: (portal) => `De tu alerta de ${TEXTOS.portales[portal]}`,
  sinEnlaceAlerta: (portal) => `Sin enlace: búscala en ${TEXTOS.portales[portal]} por su título.`,
  resumenDeAlerta: "La alerta solo trae un resumen. Léela entera en la web de origen.",
  deMisAlertas: (n) => `De mis alertas (${n})`,
  // «Alertas de empleo» (RF-11.36i y 11.36j). Un paso es un texto o, con su captura, { texto, imagen, alt }.
  alertas: {
    paraQue: "Una dirección tuya en Horma para tus alertas de empleo: sus ofertas entran solas en Ofertas.",
    copiaAlTuyo: (correo) => `El correo que llegue a esa dirección se copia a ${correo}, salvo las alertas: esas entran en Ofertas y no se te copian.`,
    sinCorreo: "Añade antes tu correo en ",
    sinCorreoDonde: "Tu perfil",
    sinCorreoPorQue: ": ahí te llegarán las copias, el código de confirmación y los avisos.",
    crear: "Crear mi dirección",
    creada: "Dirección creada.",
    copiar: "Copiar",
    copiada: "Dirección copiada.",
    esperando: "Esperando tu primera alerta",
    llega: (fecha) => `Llega: última, el ${fecha}`,
    yaLlega: (nombres) => nombres.map((n) => `Ya llega tu alerta de ${n}`).join(". ") + ".",
    crearEn: (portal) => `1. Crea la alerta en ${portal}`,
    reenviar: "2. Haz que tu correo la reenvíe a Horma",
    remitente: (r) => `El filtro va con la dirección completa que envía la alerta, ${r}, no solo con el dominio: así el resto de correos del portal se queda contigo.`,
    despues: "3. Espera a la siguiente alerta",
    despuesTexto: () => `Cuando llegue la primera, Horma te avisa y sus ofertas aparecen en Ofertas.`,
    remitentes: {
      indeed: "donotreply@jobalert.indeed.com",
      linkedin: "jobalerts-noreply@linkedin.com",
      infojobs: "ofertas@push.infojobs.net",
    },
    portales: {
      indeed: [
        "Entra en es.indeed.com con tu cuenta y busca el puesto y el lugar que quieres.",
        "En los resultados, activa la alerta de empleo por correo para esa búsqueda.",
        "La alerta llega al correo de tu cuenta de Indeed: en ese correo es donde pones el reenvío.",
      ],
      linkedin: [
        "Entra en LinkedIn, abre «Empleos» y busca el puesto y el lugar que quieres.",
        "En los resultados, activa la alerta de esa búsqueda y elige recibirla por correo.",
        "La alerta llega a tu correo principal de LinkedIn: en ese correo es donde pones el reenvío.",
      ],
      infojobs: [
        "Entra en InfoJobs con tu cuenta y busca el puesto y el lugar que quieres.",
        "En los resultados, crea la alerta de esa búsqueda para recibirla por correo.",
        "La alerta llega al correo de tu cuenta de InfoJobs: en ese correo es donde pones el reenvío.",
      ],
    },
    correos: [
      { nombre: "Gmail", pasos: (direccion, remitente) => [
        "En Gmail, desde un ordenador, abre el engranaje y «Ver todos los ajustes».",
        "En «Reenvío y correo POP/IMAP», pulsa «Añadir una dirección de reenvío» y pega " + direccion + ".",
        "Gmail manda un código de confirmación a esa dirección y Horma te lo copia a tu correo. Ábrelo y confirma. Deja el reenvío general desactivado.",
        "En «Filtros y direcciones bloqueadas», pulsa «Crear un filtro nuevo», pon " + remitente + " en «De» y pulsa «Crear filtro».",
        "Marca «Reenviarlo a», elige " + direccion + " y guarda el filtro.",
      ] },
      { nombre: "Outlook", pasos: (direccion, remitente) => [
        "En Outlook en la web, abre el engranaje, «Correo» y «Reglas», y pulsa «Agregar nueva regla».",
        "Ponle un nombre y, en la condición «De», escribe " + remitente + ".",
        "En la acción elige «Redirigir a» y pega " + direccion + ". No elijas «Reenviar a»: cambia el remitente y Horma no reconocería la alerta.",
        "Guarda la regla.",
      ] },
    ],
  },
  corregirMotivo: "¿En qué nos hemos equivocado? Corrígenos (opcional)",
  corregirNota: "Compatibilidad que te parece justa (opcional)",
  correccionRango: "La compatibilidad va de 0 a 100. Si no rellenas nada más, escribe al menos un motivo o información nueva.",
  correccionGuardada: "Corrección guardada. Gracias.",
  // «Corregir explicación» con información nueva (RF-10.15 a 10.15e)
  corregirAyuda: "Si pones una compatibilidad, tu lista usa la tuya para ordenar, filtrar y dar el veredicto. El equipo de Horma revisa la tuya y el motivo. La información nueva solo se usa en las candidaturas nuevas de esta oferta. Tu perfil no cambia hasta que tú lo confirmes.",
  informacionNueva: "Información nueva sobre ti (opcional)",
  informacionAyuda: "Algo que no consta en tu CV y que Horma puede usar en esta oferta",
  informacionTuya: (t) => `Información que añadiste para esta oferta: ${t}`,
  guardarEnPerfil: "¿Guardarla también en tu perfil para futuras candidaturas?",
  guardarEnPerfilSi: "Sí, revisarla",
  guardarEnPerfilNo: "No, solo para esta oferta",
  guardarEnPerfilHecho: "Hecho. La tienes en Perfil, en «Por resolver»: nada cambia hasta que la confirmes.",
  guardarEnPerfilEnlace: "Ir a Perfil",
  soloEstaOferta: "De acuerdo: solo se usa en las candidaturas nuevas de esta oferta.",
  propuestaEtiqueta: "Propuesta tuya",
  propuestaDonde: "¿Dónde la guardamos?",
  propuestaRevisar: "Revisar y guardar",
  propuestaGuardar: "Guardar en mi perfil",
  propuestaDescartada: "Propuesta descartada. Tu perfil no ha cambiado.",
  tuNota: (tuya, horma) => `Mi valoración: ${tuya} · Horma: ${horma}`,
  quitarNota: "Quitar mi valoración",
  loQueVioHorma: (n) => `Lo que vio Horma (${n})`,
  porqueTitulo: (nota) => (nota == null || nota >= 50 ? "Por qué te la recomendamos" : "Por qué no te la recomendamos"),   // RF-12.41
  sinNota: "Esta oferta todavía no tiene compatibilidad. Horma la calculará sola; si la quieres ya, pulsa «Puntuar ahora».",
  explicacionRetirada: "No mostramos la explicación de esta oferta: mencionaba un dato personal (como tu edad, sexo, salud o religión) y Horma nunca los usa para recomendar. La compatibilidad solo tiene en cuenta tu experiencia, formación e idiomas, y sigue siendo válida.",
  desfasada: "Esta compatibilidad se calculó con una versión anterior de tu perfil.",
  conCarta: "CV y carta",
  teFalta: "Te falta o no consta",   // RF-21.30
  deDondeSale: "De dónde sale",
  presupuesto: "Hoy ya hemos trabajado todo lo posible para ti. Mañana seguimos.",
  errorPuntuar: "No se ha podido puntuar esta oferta. Inténtalo otra vez.",
  errorPuntuacion: "El cálculo de compatibilidad se ha detenido por un error. Lo ya calculado se conserva.",
  errorPresupuesto: "Hoy ya hemos trabajado todo lo posible para ti. Lo ya calculado se conserva.",
  fuenteDesconocida: "Fuente no reconocida por Horma",
  sinFuente: "Sin fuente indicada",
  anadirIntro: "Es solo tuya: nadie más la ve.",
  contratada: "Nos alegramos mucho por ti, esperamos que no vuelvas por aquí.",   // RF-10.17
  anadirOculta: "Oferta añadida. No la ves porque en «Qué buscas» tienes desmarcado «Incluir las ofertas que añado».",
  anadirPuesto: (t) => `Hemos añadido «${t}» a tus puestos de «Qué buscas». Puedes quitarlo cuando quieras.`,
  anadirUrl: "Horma lee la página; si no puede, envía la dirección a un servicio externo. LinkedIn, Indeed, Glassdoor e InfoJobs no se pueden leer: pega su texto.",
  anadirRepetida: "Esa oferta ya la habías añadido.",
  anadidaYa: (f) => `Ya añadiste esta oferta el ${f}.`,
  lectorPrograma: "Los programas que reciben tu CV antes que una persona: comprueban que pueden leer su texto.",   // D.1
  lectorIa: "Una IA que lee tu CV y busca una prueba de cada requisito de la oferta.",
  lectorPersona: "Una persona que lo mira deprisa. Estas son las cosas que puedes cambiar para que lo entienda mejor.",
  comprobadoConCambios: "Comprobado con tus cambios",   // D.4 del lote D
  releer: "Volver a leer",   // D-314
  releyendo: "Volviendo a leer…",
  // «Tu entrevista» (spec 016, RF-16.29)
  entrevista: {
    titulo: "Tu entrevista",
    explicacion: "Preguntas de recruiter que respondes por escrito o dictando. Horma usa lo que cuentas en tus CV y cartas.",
    intro: "Unos 25 minutos. Puedes dejarla a medias y seguir luego.",
    delicados: "Cuenta solo lo profesional. No hace falta que hables de salud, familia, creencias ni de nada personal: Horma quita los datos delicados que detecta, pero puede escaparse alguno.",
    empezar: "Empezar mi entrevista",
    preparando: "Preparando tus preguntas…",
    avance: (i, n) => `Pregunta ${i} de ${n}`,
    soloProfesional: "Cuenta solo lo profesional",
    reintentar: "Reintentar",
    tareaSinEmpezar: "Cuéntanos tu trayectoria en una entrevista de unos 25 minutos; puedes parar cuando quieras.",
    tareaEmpezar: "Empezar",
    tareaContinuar: "Continuar",
    tareaSinResponder: (n) => (n === 1 ? "Responde la pregunta que te queda de la entrevista" : `Responde las ${n} preguntas que te quedan de la entrevista`),
    guardarSeguir: "Guardar y seguir",
    saltar: "Saltar",
    noContar: "Prefiero no contarlo",
    terminar: "Terminar por hoy",
    pausada: "Guardado. La entrevista sigue donde la dejaste.",
    hecha: "Has terminado tu entrevista. Estas son tus respuestas.",
    sinRespuestas: "No hay respuestas todavía.",
    hechaConPendientes: (n) => (n === 1 ? "Has terminado tu entrevista. Te queda 1 pregunta sin responder: puedes contestarla cuando quieras."
      : `Has terminado tu entrevista. Te quedan ${n} preguntas sin responder: puedes contestarlas cuando quieras.`),
    masPreguntas: (n) => (n === 1 ? "Responder 1 pregunta más" : `Responder ${n} preguntas más`),
    contar: "Contar algo más",
    contarAyuda: "Un logro, un proyecto o algo de tu forma de trabajar.",
    quitadas: "Hemos quitado esto porque parece un dato delicado. Si hace falta, escríbelo sin él.",
    editar: "Editar",
    borrar: "Borrar",
    guardar: "Guardar",
    cancelar: "Cancelar",
    guardada: "Respuesta guardada.",
    borrada: "Respuesta borrada.",
    declinada: "Prefieres no contarlo",
    vacia: "Escribe tu respuesta o elige «Prefiero no contarlo».",
    estilo: "Estamos reanalizando «Cómo escribes» con tus respuestas.",
    estiloEditado: "Tu guía de estilo está editada: Horma no la cambia sola.",
    actualizarEstilo: "Actualizar con mi entrevista",
    actualizarAviso: "Esto sustituye tu guía de estilo editada por una nueva hecha con tus documentos y tu entrevista.",
    sugerenciaBoton: "Dame una orientación",
    sugerenciaEspera: "Preparando una orientación…",
    sugerenciaTitulo: "Una orientación, no tu respuesta",
    sugerenciaLinea: "Escríbela con tus palabras. Horma no guarda esta sugerencia ni la usa en tus CV y cartas.",
    ajusteTitulo: "Tu entrevista",
    ajusteDificiles: "Incluir preguntas difíciles",
    ajusteAyuda: "Preguntas sobre un error, un conflicto o una crítica. Apagado, no salen, tampoco las ya preparadas.",
  },
  // «Horma envía por ti» (spec 011, parte 2). Los textos que ella acepta vienen del servidor.
  envio: {
    bloque: {
      activo: "El envío automático está encendido.",
      pausado: "El envío automático está en pausa.",
      inactivo: "El envío automático está apagado: solo sale lo que tú pidas.",
      apagado: "Horma tiene el envío parado para todo el mundo. No sale nada hasta que lo vuelva a encender.",
      hoy: (n, tope) => `Hoy: ${n} de ${tope}`,
      pararTodo: "Parar todo",
      pararTodoHecho: "Parado. No saldrá nada de lo que estaba pendiente.",
      ajustes: "Ajustes",
      reanudar: "Reanudar",
      proponer: "Has parado más de una de cada cinco. ¿Quieres pausar el envío automático?",
      siPausar: "Sí, pausar",
      no: "No",
    },
    paraEl: { hoy: "Para hoy", manana: "Para mañana", despues: (d) => `Para el ${d}` },
    pararUno: {
      boton: "Parar",
      porque: "¿Por qué la paras?",
      opciones: { empresa: "No quiero esta empresa", oferta: "La oferta no me encaja",
        textos: "El CV o la carta no me convencen", otro: "Otro motivo" },
    },
    retirar: {
      titulo: "Retirar esta candidatura",
      etiqueta: "Texto para la empresa",
      ayuda: "Horma no puede deshacer un envío. Copia este texto y mándaselo tú a la empresa.",
      copiar: "Copiar el texto",
      copiado: "Texto copiado.",
      texto: (puesto, empresa, nombre) => `Hola, equipo de ${empresa}:\n\nOs pido que retiréis mi candidatura para el puesto de ${puesto} y que borréis mis datos de este proceso.\n\nGracias y un saludo,\n${nombre}`,
    },
    admin: {
      apagado: "Apagado general del envío",
      apagar: "Parar todos los envíos",
      encender: "Volver a permitir los envíos",
      estaApagado: "Parado: no sale ningún envío de nadie.",
      estaEncendido: "En marcha.",
      sinPortales: "Todavía no se ha comprobado ningún portal.",
      enMarcha: "En marcha",
      enPausa: "En pausa",
      nunca: "Sin comprobar",
      reactivar: "Reactivar",
      columnas: ["Portal", "Estado", "Última comprobación", "Último fallo"],
      nombres: {
        mentira: "Portal de mentira",
        teamtailor: "Copia de Teamtailor",
      },
    },
    registro: {
      titulo: "Envíos",
      prueba: "Prueba: no sale a ninguna empresa",
      estados: {
        en_tanda: "En la cola de envío",
        enviando: "Enviándose",
        enviada: "Enviada",
        sin_confirmar: "Sin confirmar",
        fallida: "No se pudo enviar",
        enviala_tu: "Envíala tú",
      },
      ver: "Ver el registro",
      origenes: {
        contacto: "de tu contacto",
        direccion: "tu dirección de Horma",
        documento: "tu documento",
        regla: "regla de Horma",
        permiso: "lo que escribiste en Envío automático",
        datos: "dato cifrado",
        guardada: "respuesta guardada",
        perfil: "de tu perfil",
        tuya: "tu respuesta",
      },
      blanco: "En blanco",
      cifrado: "No se guarda a la vista",
      documentos: { cv: "CV (PDF)", carta: "Carta (PDF)", captura: "Captura" },
      politica: "Política de la empresa",
      canales: {
        mentira: "Canal: portal de mentira",
        teamtailor: "Canal: copia de Teamtailor",
      },
      enviadaEl: (f) => `Enviada el ${f}`,
      coste: (c) => `Coste: ${c.toFixed(3)} USD`,
      enlace: "Abrir la oferta",
      respuestas: {   // lo que contestó la empresa (RF-11.19b)
        confirmacion: "La empresa confirma que la ha recibido",
        entrevista: "Te proponen una entrevista",
        rechazo: "No siguen adelante",
        piden_informacion: "Te piden información",
      },
      deshacer: "Deshacer",
      contestado: "Ya he contestado",
    },
    pendientes: {
      tuRespuesta: "Tu respuesta",
      elige: "Elige una",
      responder: "Responder",
      guardar: "Guardar esta respuesta para otros envíos",
      politica: "Leer su política",
      igual: "Envíala igual",
      yo: "La envío yo",
      descartar: "Descártala",
      marcar: { consentimiento: "Doy mi permiso", declaracion: "Lo declaro" },
      motivos: {
        pregunta: "La empresa pregunta algo que no consta en lo tuyo.",
        dato: "La empresa exige este dato. Se guarda cifrado.",
        consentimiento: "Esto solo puedes aceptarlo tú.",
        declaracion: "Esto es una declaración sobre ti: solo la haces tú.",
        delicada: "Pregunta un dato especialmente protegido: Horma no lo contesta.",
        eliminatorio: "Pide un requisito que no consta en tu perfil.",
        captcha: "El portal pide un captcha: este envío lo haces tú.",
        portal: "El portal ha cambiado y está en pausa.",
        aviso: "Revisa este aviso antes de que salga.",
      },
    },
    titulo: "Horma envía por ti",
    interruptor: "Enviar candidaturas por mí",
    ayuda: "Las ofertas que cumplan tu búsqueda salen solas. Modo de prueba: no se envía nada a ninguna empresa.",
    enviala: "Envíala por mí",
    activar: "Activar",
    soloEsta: "Desde aquí solo se envía esta oferta: el envío automático sigue apagado.",
    minimo: "Compatibilidad mínima",
    tope: "Máximo al día",
    hora: "Hora del envío",
    dias: "Días",
    puestos: "Puestos que Horma envía",
    sinPuestos: "Aún no tienes puestos en «Qué buscas».",
    reutilizar: "Reutilizar respuestas",
    misma: "Solo la misma pregunta",
    parecida: "La misma o una parecida",
    nunca: "Nunca reutilizar",
    entran: (n) => (n === 1 ? "Hoy entraría 1 oferta. Ver cuál" : `Hoy entrarían ${n} ofertas. Ver cuáles`),
    pendiente: "pendiente de ti: pide algo que no consta en tu perfil",
    tuDireccion: (d) => `Tu dirección de Horma: ${d}`,
    copias: (c) => `Las copias y los avisos te llegan a ${c}.`,
    anadeCorreo: "Añade tu correo en Perfil para poder activarlo",
    cambiado: "Has cambiado lo que buscas. ¿Lo aplico también a lo que envío por ti?",
    aplicar: "Sí, aplícalo",
    noAplicar: "No",
    copiar: "Copiar",
    copiada: "Dirección copiada.",
    pausar: "Pausar",
    reanudar: "Reanudar",
    parar: "Parar todo",
    parado: "Parado: no sale nada.",
    eliminar: "Eliminar",
    permiso: "Permiso de trabajo",
    pais: "País",
    puedo: "Puedo trabajar",
    patrocinio: "Necesito patrocinio",
    anadirPais: "Añadir país",
    guardarPermiso: "Guardar permiso",
    guardarDatos: "Guardar para otros envíos mi nacionalidad, fecha de nacimiento y tipo de permiso",
    respuestas: "Ver y editar tus respuestas guardadas",
    guardado: "Guardado.",
  },
  leidoAntes: "Leído antes de tus cambios",   // RF-13.19
  constaEnPerfil: "consta en tu perfil: escríbelo en el CV",   // RF-13.18
  noConstaEnPerfil: "no consta en tu perfil",
  leyendoOriginal: "Leyendo la oferta original…",   // RF-13.36
  seguirConExtracto: "Seguir con el extracto",   // RF-13.36b
  sinCarta: "Sin carta, solo el CV",   // T23 (013)
  avisoExtracto: "Preparada con un extracto de la oferta: pueden faltar requisitos.",   // RF-13.36c
  avisoSinTexto: "Preparada sin el texto completo de la oferta: pueden faltar requisitos.",   // RF-13.36c
  anadirUrlFallida: "Estamos teniendo problemas para leer esa dirección. Mejor copia y pega aquí el texto de la oferta.",
  anadirError: "No se ha podido analizar la oferta añadida. Prueba a pegar su texto de nuevo.",
  nadaQueCalificar: "No queda ninguna oferta por calificar.",
  sinCandidaturas: "Todavía no tienes candidaturas.",
  revisaFalta: "Horma no pudo cerrar algo por su cuenta: revisa el CV y la carta con cuidado.",
  editaDocumento: "Lo que escribas es tuyo: Horma lo vuelve a comprobar y lo que no esté en tu CV saldrá en «Revisa esto».",
};

// --- Uso y avisos sin dinero (spec 017, U y E). Los datos son los de `GET /api/uso`: candidaturas y fechas. ----
const MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
  "noviembre", "diciembre"];
const diaYMes = (iso) => `${Number(iso.slice(8, 10))} de ${MESES[Number(iso.slice(5, 7)) - 1]}`;
const mesDe = (iso) => MESES[Number(iso.slice(5, 7)) - 1];

const USO = {
  soloCuentan: "Solo cuentan las candidaturas que preparamos. Puntuar ofertas, tu perfil y tu entrevista no las gastan.",
  gratuito: "Preparamos tu CV y tu carta para cada oferta, con la cita de cada línea. Mira un ejemplo.",
  gratuitoOferta: "Preparamos tu CV y tu carta para esta oferta, con la cita de cada línea. Mira un ejemplo.",
  siLaPides: "Hoy ya hemos trabajado todo lo posible para ti. Si la pides ahora, la preparamos mañana.",
  sinPuntuarGratuito: "Con un paquete o un pase puntuamos también esta oferta.",
  masManana: "Mañana puntuamos más ofertas. Para ver ya la compatibilidad de una, ábrela y pulsa «Puntuar ahora».",
  verEjemplo: "Ver un ejemplo",
  tengoCodigo: "Tengo un código",
  codigo: "Tu código",
  activar: "Activar",
  guardarOferta: "Guardar oferta",
  enEspera: "En espera. La preparamos mañana.",
  quitarEspera: "Quitar de la espera",
  guardada: "Guardada. Cuando vuelvas a tener candidaturas, te preguntamos antes de prepararla: no usamos ninguna sin que tú lo digas.",
  guardadaMes: (mes) => `Guardada para ${mes}. El día 1 te preguntamos antes de prepararla: no usamos ninguna candidatura sin que tú lo digas.`,
  quitar: "Quitar",
  preparar: "Preparar",
};

const conSusCandidaturas = (n) => `${n === 1 ? "1 candidatura" : `${n} candidaturas`}`;

// Lo de arriba en Candidaturas (RF-17.14 a 17.16), línea a línea. Sin «solo cuentan», que va debajo.
function lineasDeUso(u) {
  const c = u.candidaturas;
  const agotadas = `Has usado las ${c.total} candidaturas de tu pase. Todo lo que has hecho sigue aquí.`;
  if (u.aviso === "sin_plan") {
    const acabo = c.pase_acabo ? [`Tu pase acabó el ${diaYMes(c.pase_acabo)}. Todo lo que has hecho sigue aquí.`] : [];
    return [...acabo, USO.gratuito];
  }
  if (u.plan === "gratuito") return [`Te quedan ${conSusCandidaturas(c.quedan)} de tu paquete. No caducan.`];
  if (u.aviso === "agotadas") return [agotadas];
  if (u.aviso === "quedan_pocas") {
    return [`Te quedan ${conSusCandidaturas(c.quedan)}. Tu pase acaba el ${diaYMes(c.pase_hasta)}.`];
  }
  const lineas = [`Candidaturas de tu pase: ${c.usadas} de ${c.total}. Tu pase acaba el ${diaYMes(c.pase_hasta)}.`];
  if (c.paquete) lineas.push(`Y ${c.paquete} de tu paquete, que no caducan.`);
  return lineas;
}

// Lo que sale bajo la lista de Ofertas (RF-17.13 y 17.43): con ofertas en un lote, cuántas faltan; si no, y solo con lo
// que Horma hace sola agotado, que seguimos mañana.
function textoBajoLaLista(u, pendientes) {
  if (!u) return "";
  if (u.en_lote > 0) {
    return u.en_lote === 1
      ? "Estamos puntuando 1 oferta más: suele estar en una hora. Para ver ya su compatibilidad, ábrela y pulsa «Puntuar ahora»."
      : `Estamos puntuando ${u.en_lote} ofertas más: suelen estar en una hora. Para ver ya la compatibilidad de una, ábrela y pulsa «Puntuar ahora».`;
  }
  return pendientes && u.puntuar_sola_agotado && !u.margen ? USO.masManana : "";
}

// Sin margen del día o del periodo (RF-17.17): el mensaje que sale en Ofertas, Candidaturas y Perfil.
function textoDeMargen(u) {
  if (!u.margen) return "";
  if (u.margen === "dia") return "Hoy ya hemos trabajado todo lo posible para ti. Mañana seguimos.";
  if (u.plan === "pase") {
    return `Con tu pase ya hemos trabajado todo lo posible para ti. Tu pase acaba el ${diaYMes(u.vuelve)}. Todo lo que has hecho sigue aquí.`;
  }
  return `Este mes ya hemos trabajado todo lo posible para ti. Seguimos el ${diaYMes(u.vuelve)}. Todo lo que has hecho sigue aquí.`;
}

// «Preparar candidatura» cambia de nombre cuando no puede prepararla ahora (RF-17.16, 17.17).
function botonDePreparar(u) {
  if (u.aviso === "dia") return "Preparar mañana";
  if (u.aviso === "periodo" && u.plan === "gratuito") return `Guardar para ${mesDe(u.vuelve)}`;
  if (u.aviso === "agotadas" || u.aviso === "periodo") return USO.guardarOferta;
  return "Preparar candidatura";
}

// Lo que se dice junto al botón de la oferta; en «sin_plan» sale al pulsarlo.
function textoJuntoAPreparar(u) {
  if (u.aviso === "dia") return USO.siLaPides;
  if (u.aviso === "agotadas" || u.aviso === "quedan_pocas") return lineasDeUso(u)[0];
  if (u.aviso === "periodo") return textoDeMargen({ ...u, margen: "periodo" });
  return "";
}

// El «cuándo» de lo que se aplaza: mañana, el fin del pase o el día 1 (RF-17.22).
const cuandoVuelve = (u) => (u && u.margen === "periodo" ? `el ${diaYMes(u.vuelve)}` : "mañana");
const textoDePerfilAplazado = (u) => `Tus archivos están guardados; rehacemos tu perfil ${cuandoVuelve(u)}.`;
const textoDeAnadirAplazada = (u) => (u && u.margen === "periodo"
  ? `Oferta guardada. La analizamos ${cuandoVuelve(u)}.`
  : "Oferta guardada. La analizamos mañana: hoy ya hemos trabajado todo lo posible para ti.");

// La pregunta al volver a tener candidaturas (RF-17.21).
function preguntaDeGuardadas({ total, abiertas }) {
  const una = abiertas === 1;
  const guardadas = total === 1 ? "Guardaste 1 oferta" : `Guardaste ${total} ofertas`;
  return {
    texto: `${guardadas}; ${una ? "1 sigue abierta" : `${abiertas} siguen abiertas`}. ¿${una ? "La" : "Las"} preparamos? ${una ? "Usará 1" : `Usarán ${abiertas}`} de tus candidaturas.`,
    boton: una ? "Preparar la oferta" : `Preparar las ${abiertas}`,
  };
}
