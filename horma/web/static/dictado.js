// «Respuesta con dictado» (spec 016, RF-16.13 y RF-16.20 a 16.24): un cuadro de texto con micrófono que usa el
// reconocimiento de voz del navegador. Horma recibe solo el texto: ninguna petición lleva audio. Se pinta con
// textContent (helper nodo, comun.js).
const DICTADO_MAXIMO = 5000;
const DICTADO_IDIOMA = "es-ES";
const DICTADO_OFRECIDA = "horma.dictado.descarga_ofrecida";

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

// `etiqueta`: la pregunta. `valor`: texto de partida. `alCambiar(texto)`: cada vez que cambia. Devuelve
// `{ caja, campo }`; `campo.value` es la respuesta.
function respuestaConDictado({ etiqueta, valor = "", maximo = DICTADO_MAXIMO, alCambiar = () => {} }) {
  const caja = nodo("div", null, "dictado");
  const campo = nodo("textarea");
  campo.maxLength = maximo;
  campo.value = valor;
  campo.rows = 5;
  const lista = nodo("label");
  lista.append(nodo("span", etiqueta), campo);
  const ideal = nodo("p", "Lo ideal: lo que dirías en 1 o 2 minutos, como en una entrevista real.", "suave ayuda");
  const contador = nodo("span", "", "suave");
  const estado = nodo("span", "", "suave");
  estado.setAttribute("role", "status");
  const fila = nodo("div", null, "fila");
  const mic = nodo("button", "Dictar", "secundario");
  mic.type = "button";
  mic.hidden = true;
  mic.setAttribute("aria-pressed", "false");
  const aviso = nodo("div", null, "panel");
  aviso.hidden = true;
  const ayudaTeclado = nodo("p", "En el móvil también puedes dictar con el micrófono de tu teclado.", "suave ayuda");
  ayudaTeclado.hidden = true;
  fila.append(mic, estado, contador);
  caja.append(lista, ideal, fila, aviso, ayudaTeclado);

  const Reco = reconocimientoDelNavegador();
  let reco = null;
  let base = "";
  let modoLocal = false;
  let dictando = false;

  const pintarContador = () => {
    contador.textContent = `${campo.value.length} de ${maximo}`;
    if (campo.value.length >= maximo) {
      estado.textContent = "Has llegado al máximo. En una entrevista real, intenta no pasar de 2 minutos.";
    }
  };
  const cambio = () => { pintarContador(); alCambiar(campo.value); };
  campo.addEventListener("input", cambio);
  pintarContador();

  function parar() {
    if (reco) reco.stop();
    dictando = false;
    mic.textContent = "Dictar";
    mic.setAttribute("aria-pressed", "false");
  }

  function empezar() {
    reco = new Reco();
    reco.lang = DICTADO_IDIOMA;
    reco.continuous = true;
    reco.interimResults = true;
    if (modoLocal) reco.processLocally = true;
    base = campo.value;
    reco.onresult = (e) => {
      let dictado = "";
      for (let i = 0; i < e.results.length; i++) dictado += e.results[i][0].transcript;
      const { texto, lleno } = juntarDictado(base, dictado, maximo);
      campo.value = texto;
      cambio();
      if (lleno) parar();
    };
    reco.onerror = () => { parar(); estado.textContent = "No se pudo dictar. Puedes escribir tu respuesta."; };
    reco.onend = () => { if (dictando) parar(); };
    reco.start();
    dictando = true;
    mic.textContent = "Dictando… Pulsa para parar";
    mic.setAttribute("aria-pressed", "true");
    estado.textContent = modoLocal ? "Tu voz se convierte en texto en tu dispositivo y no sale de él." : "";
  }

  mic.addEventListener("click", () => (dictando ? parar() : empezar()));

  function mostrarAviso(titulo, texto, acciones) {
    aviso.replaceChildren(nodo("p", titulo, "alerta"), nodo("p", texto));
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
          aviso.hidden = true;
          mic.hidden = false;
          estado.textContent = "Tu voz se convierte en texto en tu dispositivo y no sale de él.";
        } catch (e) {
          estado.textContent = "No se pudo descargar el idioma.";
        }
      }], ["Ahora no", "secundario", async () => {
        try { localStorage.setItem(DICTADO_OFRECIDA, "1"); } catch (e) { /* sin almacenamiento */ }
        aviso.hidden = true;
        await elegir();
      }]]);
  }

  async function elegir() {
    const local = await dictadoLocal(Reco);
    let ofrecida = false;
    try { ofrecida = localStorage.getItem(DICTADO_OFRECIDA) === "1"; } catch (e) { /* sin almacenamiento */ }
    const consentimiento = Reco ? await consentimientoDeLaNube() : false;
    const modo = decidirDictado({ api: !!Reco, local, consentimiento, descargaOfrecida: ofrecida });
    if (modo === "sin_api") return sinDictado();
    if (modo === "local") { modoLocal = true; mic.hidden = false; estado.textContent = "Tu voz se convierte en texto en tu dispositivo y no sale de él."; return; }
    if (modo === "descargar") return avisoDeDescarga();
    if (modo === "nube") return usarNube();
    avisoDeNube();
    mic.hidden = true;
  }
  elegir();
  return { caja, campo };
}
