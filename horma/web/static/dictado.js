// «Respuesta con dictado» (spec 016, RF-16.13 y RF-16.20 a 16.24): un cuadro de texto con micrófono que usa el
// reconocimiento de voz del navegador. Horma recibe solo el texto: ninguna petición lleva audio. Se pinta con
// textContent (helper nodo, comun.js). Como en las notas de voz: un icono de micrófono; mientras dicta, unas barras que
// se mueven cuando le oye, el tiempo, «Descartar» y «Enviar».
const DICTADO_MAXIMO = 5000;
const DICTADO_IDIOMA = "es-ES";
const DICTADO_OFRECIDA = "horma.dictado.descarga_ofrecida";
const DICTADO_ESPERA_SIGNOS = 15000;   // ms: si los signos no llegan, se queda lo dictado

// Qué hace el dictado según lo que ofrece el navegador. `local` es el resultado de `available()` con
// procesado local («available», «downloadable», «downloading», «unavailable») o null si el navegador no lo
// sabe; `consentimiento`, si ya aceptó la nube; `descargaOfrecida`, si ya se le ofreció bajar el idioma.
function decidirDictado({ api, local, consentimiento, descargaOfrecida }) {
  if (!api) return "sin_api";
  if (local === "available") return "local";
  if ((local === "downloadable" || local === "downloading") && !descargaOfrecida) return "descargar";
  return consentimiento ? "nube" : "nube_pide_aviso";
}

// El texto con lo dictado detrás, sin pasar del máximo; `lleno` dice si se ha llegado al tope.
function juntarDictado(base, dictado, maximo = DICTADO_MAXIMO) {
  const separador = base && dictado && !/\s$/.test(base) ? " " : "";
  const todo = `${base}${separador}${dictado}`;
  return { texto: todo.slice(0, maximo), lleno: todo.length >= maximo };
}

function reconocimientoDelNavegador() {
  return window.SpeechRecognition || window.webkitSpeechRecognition || null;
}

async function dictadoLocal(Reco) {
  if (!Reco || typeof Reco.available !== "function") return null;
  try {
    return await Reco.available({ langs: [DICTADO_IDIOMA], processLocally: true });
  } catch (e) {
    return null;
  }
}

async function consentimientoDeLaNube() {
  const r = await api("/api/cuenta/consentimientos");
  return r.ok && (r.datos || []).some((c) => c.tipo === "dictado_nube");
}

function tiempoDictado(segundos) {
  return `${Math.floor(segundos / 60)}:${String(segundos % 60).padStart(2, "0")}`;
}

function iconoDictado(trazo) {
  const NS = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(NS, "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("aria-hidden", "true");
  const camino = document.createElementNS(NS, "path");
  camino.setAttribute("d", trazo);
  svg.append(camino);
  return svg;
}

const TRAZO_MICRO = "M12 15a3 3 0 0 0 3-3V6a3 3 0 0 0-6 0v6a3 3 0 0 0 3 3Zm-6-3a6 6 0 0 0 12 0M12 18v3";
const TRAZO_ENVIAR = "M4 12 20 5l-5 15-3.5-6.5Z";

// `etiqueta`: la pregunta. `valor`: texto de partida. `alCambiar(texto)`: cada vez que cambia. Devuelve
// `{ caja, campo }`; `campo.value` es la respuesta.
function respuestaConDictado({ etiqueta, oculta = false, valor = "", maximo = DICTADO_MAXIMO, alCambiar = () => {}, alEnviar = null,
  botonEnviar = null }) {
  const caja = nodo("div", null, "dictado");
  const campo = nodo("textarea");
  campo.maxLength = maximo;
  campo.value = valor;
  campo.rows = 5;
  const lista = nodo("label");
  lista.append(nodo("span", etiqueta, oculta ? "solo-lector" : null), campo);
  const ideal = nodo("p", "Lo ideal: lo que dirías en 1 o 2 minutos, como en una entrevista real.", "suave ayuda");
  const contador = nodo("span", "", "suave contador");
  // RF-21.38: el aviso del modo del dictado, justo encima de la caja mientras dicta.
  const modo = nodo("p", "Tu voz se convierte en texto en tu dispositivo y no sale de él.", "suave ayuda");
  modo.hidden = true;
  const estado = nodo("span", "", "suave");
  estado.setAttribute("role", "status");
  const fila = nodo("div", null, "fila");
  const mic = nodo("button", null, "secundario boton-icono");
  mic.type = "button";
  mic.hidden = true;
  mic.setAttribute("aria-label", "Dictar");
  mic.title = "Dictar";
  mic.append(iconoDictado(TRAZO_MICRO));
  // La barra de mientras dicta: descartar, lo que se oye y enviar
  const grabando = nodo("div", null, "grabando");
  grabando.hidden = true;
  const descartar = nodo("button", "Descartar", "secundario");
  descartar.type = "button";
  const ondas = nodo("span", null, "ondas");
  ondas.setAttribute("aria-hidden", "true");
  for (let i = 0; i < 12; i++) ondas.append(nodo("i"));
  const reloj = nodo("span", "0:00", "reloj");
  const oido = nodo("span", "", "suave");
  oido.setAttribute("role", "status");
  const enviar = nodo("button", null, "primario boton-icono");
  enviar.type = "button";
  const rotuloEnviar = alEnviar ? "Enviar" : "Terminar de dictar";
  enviar.setAttribute("aria-label", rotuloEnviar);
  enviar.title = rotuloEnviar;
  enviar.append(iconoDictado(TRAZO_ENVIAR));
  grabando.append(descartar, ondas, reloj, enviar, oido);
  const aviso = nodo("div", null, "panel");
  aviso.hidden = true;
  const ayudaTeclado = nodo("p", "En el móvil también puedes dictar con el micrófono de tu teclado.", "suave ayuda");
  ayudaTeclado.hidden = true;
  fila.append(mic, estado, contador);
  // El botón de enviar de la caja (RF-21.36); mientras dicta manda el de la barra.
  let envio = null;
  if (botonEnviar) {
    envio = nodo("button", null, "primario boton-icono");
    envio.type = "button";
    envio.setAttribute("aria-label", botonEnviar);
    envio.title = botonEnviar;
    envio.append(iconoDictado(TRAZO_ENVIAR));
    envio.addEventListener("click", () => alEnviar());
    fila.append(envio);
  }
  caja.append(modo, lista, ideal, grabando, fila, aviso, ayudaTeclado);

  const Reco = reconocimientoDelNavegador();
  let reco = null;
  let base = "";
  let modoLocal = false;
  let dictando = false;

  const pintarContador = () => {
    contador.textContent = `${campo.value.length} de ${maximo}`;
    contador.hidden = campo.value.length < maximo - 500;   // solo cerca del máximo (RF-21.36)
    if (campo.value.length >= maximo) {
      estado.textContent = "Has llegado al máximo. En una entrevista real, intenta no pasar de 2 minutos.";
    }
  };
  const cambio = () => { pintarContador(); alCambiar(campo.value); };
  campo.addEventListener("input", cambio);
  pintarContador();

  let cronometro = null;
  let silencio = null;
  let alAcabar = null;      // lo que toca cuando el navegador entregue lo último que ha oído
  let descartado = false;

  function oyendo(si) {
    clearTimeout(silencio);
    grabando.classList.toggle("hablando", si);
    oido.textContent = si ? "Te estamos oyendo" : "Escuchando… habla cuando quieras";
    if (si) silencio = setTimeout(() => oyendo(false), 1500);
  }

  function parar() {
    clearTimeout(silencio);
    clearInterval(cronometro);
    if (reco) reco.stop();
    dictando = false;
    grabando.hidden = true;
    modo.hidden = true;
    mic.hidden = false;
    if (envio) envio.hidden = false;
  }

  descartar.addEventListener("click", () => {
    descartado = true;
    parar();
    campo.value = base;
    cambio();
  });
  enviar.addEventListener("click", () => {
    alAcabar = alEnviar;
    parar();
  });

  // Al terminar de dictar, un modelo pone los signos a lo dictado (nunca a lo escrito antes) y el servidor
  // comprueba que no cambia ninguna palabra (RF-16.24b). Si falla o ella ya ha tocado el texto, nada cambia.
  async function ponerSignos(antes) {
    const entero = campo.value;
    const dictado = entero.slice(antes.length).trim();
    if (!dictado || !entero.startsWith(antes)) return;
    mic.disabled = true;
    estado.textContent = "Poniendo los signos…";
    const espera = new Promise((fin) => setTimeout(() => fin({ ok: false }), DICTADO_ESPERA_SIGNOS));
    const r = await Promise.race([
      api("/api/entrevista/puntuar", { metodo: "POST", cuerpo: { texto: dictado } }), espera,
    ]).catch(() => ({ ok: false }));
    mic.disabled = false;
    estado.textContent = "";
    if (r.ok && campo.value === entero) {
      const { texto } = juntarDictado(antes, r.datos.texto, maximo);
      campo.value = texto;
      cambio();
    }
  }

  function empezar() {
    reco = new Reco();
    reco.lang = DICTADO_IDIOMA;
    reco.continuous = true;
    reco.interimResults = true;
    if (modoLocal) reco.processLocally = true;
    base = campo.value;
    descartado = false;
    alAcabar = null;
    reco.onspeechstart = () => oyendo(true);
    reco.onspeechend = () => oyendo(false);
    reco.onresult = (e) => {
      if (descartado) return;
      if (dictando) oyendo(true);
      let dictado = "";
      for (let i = 0; i < e.results.length; i++) dictado += e.results[i][0].transcript;
      const { texto, lleno } = juntarDictado(base, dictado, maximo);
      campo.value = texto;
      cambio();
      if (lleno) parar();
    };
    reco.onerror = () => { alAcabar = null; parar(); estado.textContent = "No se pudo dictar. Puedes escribir tu respuesta."; };
    reco.onend = async () => {
      if (dictando) parar();
      const sigue = alAcabar;
      alAcabar = null;
      if (!descartado) await ponerSignos(base);
      if (sigue && campo.value.trim()) sigue();
    };
    reco.start();
    dictando = true;
    mic.hidden = true;
    grabando.hidden = false;
    if (envio) envio.hidden = true;
    modo.hidden = !modoLocal;
    oyendo(false);
    const desde = Date.now();
    reloj.textContent = tiempoDictado(0);
    cronometro = setInterval(() => { reloj.textContent = tiempoDictado(Math.floor((Date.now() - desde) / 1000)); }, 500);
    estado.textContent = "";
  }

  // RF-20.21: el aviso del modo del dictado («Dictado en tu dispositivo») sale al pulsar «Dictar», no antes.
  let descargaPendiente = false;
  mic.addEventListener("click", () => (descargaPendiente ? avisoDeDescarga() : empezar()));

  function mostrarAviso(titulo, texto, acciones, clase = "alerta") {
    aviso.replaceChildren(nodo("p", titulo, clase), nodo("p", texto));
    const botones = nodo("div", null, "fila");
    for (const [rotulo, clase, accion] of acciones) {
      const b = nodo("button", rotulo, clase);
      b.type = "button";
      b.addEventListener("click", accion);
      botones.append(b);
    }
    aviso.append(botones);
    aviso.hidden = false;
  }

  function sinDictado() {
    aviso.hidden = true;
    mic.hidden = true;
    ayudaTeclado.hidden = false;
  }

  function usarNube() {
    aviso.hidden = true;
    mic.hidden = false;
  }

  function avisoDeNube() {
    mostrarAviso("Antes de dictar",
      "El dictado lo hace tu navegador: tu voz se envía a su fabricante (Google, Apple o Microsoft) para convertirla en texto. Horma solo recibe el texto, nunca el audio. Evita dictar datos de salud u otros datos delicados. Puedes escribir en su lugar.",
      [["Usar el dictado", "primario", async () => {
        const r = await api("/api/cuenta/consentimientos", { metodo: "POST", cuerpo: { tipo: "dictado_nube" } });
        if (r.ok) usarNube(); else estado.textContent = r.motivo || "No se pudo guardar tu elección.";
      }], ["Prefiero escribir", "secundario", sinDictado]]);
  }

  function avisoDeDescarga() {
    mostrarAviso("Dictado en tu dispositivo",
      "Para dictar sin que tu voz salga de tu dispositivo, el navegador tiene que descargar el idioma. Ocupa espacio en tu dispositivo; el navegador no dice cuánto antes de bajarlo.",
      [["Descargar el idioma", "primario", async () => {
        estado.textContent = "Descargando el idioma…";
        try {
          await Reco.install({ langs: [DICTADO_IDIOMA], processLocally: true });
          modoLocal = true;
          descargaPendiente = false;
          aviso.hidden = true;
          mic.hidden = false;
          estado.textContent = "";
        } catch (e) {
          estado.textContent = "No se pudo descargar el idioma.";
        }
      }], ["Ahora no", "secundario", async () => {
        try { localStorage.setItem(DICTADO_OFRECIDA, "1"); } catch (e) { /* sin almacenamiento */ }
        aviso.hidden = true;
        await elegir();
      }]], "dato");
  }

  async function elegir() {
    const local = await dictadoLocal(Reco);
    let ofrecida = false;
    try { ofrecida = localStorage.getItem(DICTADO_OFRECIDA) === "1"; } catch (e) { /* sin almacenamiento */ }
    const consentimiento = Reco ? await consentimientoDeLaNube() : false;
    const modo = decidirDictado({ api: !!Reco, local, consentimiento, descargaOfrecida: ofrecida });
    if (modo === "sin_api") return sinDictado();
    if (modo === "local") { modoLocal = true; mic.hidden = false; return; }
    descargaPendiente = modo === "descargar";
    if (descargaPendiente) { mic.hidden = false; return; }
    if (modo === "nube") return usarNube();
    avisoDeNube();
    mic.hidden = true;
  }
  elegir();
  return { caja, campo, enviar: envio };
}
