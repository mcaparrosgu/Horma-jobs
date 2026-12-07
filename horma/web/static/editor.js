// Editor con formato para el CV y la carta (RF-13.28). Por dentro se guarda el mismo Markdown de siempre; ella no lo ve.
// CV: negrita, lista y título. Carta: solo párrafos. Lo pegado entra siempre como texto sin formato.
// La parte de «bloques» no toca el DOM: convierte entre Markdown y una lista de bloques, y se prueba en node.

// --- Markdown <-> bloques --------------------------------------------------------------------------------
// Un bloque: { tipo: "p" | "li" | "h1".."h6", partes: [{ t: texto, b: negrita }] }. Cada línea del Markdown es un bloque
// (una línea vacía, un párrafo vacío), así que volver a Markdown da el mismo texto.
function partesDeMd(texto) {
  const trozos = texto.split("**");
  if (trozos.length < 3 || trozos.length % 2 === 0) return [{ t: texto, b: false }];   // sin pares: texto tal cual
  return trozos.map((t, i) => ({ t, b: i % 2 === 1 })).filter((p) => p.t !== "");
}

function mdABloques(md, tipo) {
  const bloques = [];
  for (const linea of String(md).replace(/\r\n?/g, "\n").split("\n")) {
    if (tipo === "carta") { bloques.push({ tipo: "p", partes: linea ? [{ t: linea, b: false }] : [] }); continue; }
    const titulo = linea.match(/^(#{1,6}) (.*)$/);
    const vineta = linea.match(/^- (.*)$/);
    if (titulo) bloques.push({ tipo: `h${titulo[1].length}`, partes: partesDeMd(titulo[2]) });
    else if (vineta) bloques.push({ tipo: "li", partes: partesDeMd(vineta[1]) });
    else bloques.push({ tipo: "p", partes: linea ? partesDeMd(linea) : [] });
  }
  return bloques;
}

function inlineAMd(partes) {
  let salida = "";
  for (const p of partes.reduce((acc, x) => {   // une negritas seguidas
    const ult = acc[acc.length - 1];
    if (ult && ult.b === x.b) ult.t += x.t; else acc.push({ ...x });
    return acc;
  }, [])) {
    if (!p.b || !p.t.trim()) { salida += p.t; continue; }
    const [, antes, medio, despues] = p.t.match(/^(\s*)([\s\S]*?)(\s*)$/);   // los espacios, fuera de los asteriscos
    salida += `${antes}**${medio}**${despues}`;
  }
  return salida;
}

function bloquesAMd(bloques, tipo) {
  return bloques.map((b) => {
    const texto = inlineAMd(b.partes);
    if (tipo === "carta") return texto;
    if (b.tipo === "li") return `- ${texto}`;
    const h = b.tipo.match(/^h([1-6])$/);
    return h ? `${"#".repeat(Number(h[1]))} ${texto}` : texto;
  }).join("\n");
}

// --- DOM <-> bloques (solo en el navegador) ---------------------------------------------------------------------
function partesDeNodo(n, negrita, salida) {
  if (n.nodeType === 3) { if (n.nodeValue) salida.push({ t: n.nodeValue.replace(/\u00a0/g, " "), b: negrita }); return; }
  if (n.nodeType !== 1 || n.tagName === "BR") return;
  const fuerte = negrita || n.tagName === "STRONG" || n.tagName === "B" || Number(n.style?.fontWeight) >= 600 || n.style?.fontWeight === "bold";
  for (const h of n.childNodes) partesDeNodo(h, fuerte, salida);
}

function bloquesDeDom(raiz, tipo) {
  const bloques = [];
  const uno = (n, t) => { const partes = []; partesDeNodo(n, false, partes); bloques.push({ tipo: t, partes: tipo === "carta" ? partes.map((p) => ({ ...p, b: false })) : partes }); };
  for (const n of raiz.childNodes) {
    if (n.nodeType === 3) { if (n.nodeValue.trim() || bloques.length === 0) uno(n, "p"); continue; }
    if (n.nodeType !== 1) continue;
    if (/^H[1-6]$/.test(n.tagName) && tipo !== "carta") uno(n, n.tagName.toLowerCase());
    else if (n.tagName === "UL" || n.tagName === "OL") {
      for (const li of n.children) uno(li, tipo === "carta" ? "p" : "li");
    } else uno(n, "p");
  }
  return bloques;
}

function domDeBloques(raiz, bloques) {
  raiz.replaceChildren();
  let lista = null;
  for (const b of bloques) {
    let el;
    if (b.tipo === "li") {
      if (!lista) { lista = document.createElement("ul"); raiz.append(lista); }
      el = document.createElement("li");
      lista.append(el);
    } else {
      lista = null;
      el = document.createElement(b.tipo === "p" ? "p" : b.tipo);
      raiz.append(el);
    }
    for (const p of b.partes) {
      if (p.b) { const s = document.createElement("strong"); s.textContent = p.t; el.append(s); }
      else el.append(document.createTextNode(p.t));
    }
    if (!b.partes.length) el.append(document.createElement("br"));
  }
}

// El editor: devuelve { caja, valor() }. `tipo` es "cv" o "carta"; la carta no ofrece negrita, lista ni título.
function editorConFormato(md, tipo, etiqueta) {
  const caja = document.createElement("div");
  caja.className = "editor-formato";
  const area = document.createElement("div");
  area.className = "editor-area cv-hoja" + (tipo === "carta" ? " carta-hoja" : "");
  area.contentEditable = "true";
  area.setAttribute("role", "textbox");
  area.setAttribute("aria-multiline", "true");
  area.setAttribute("aria-label", etiqueta);
  domDeBloques(area, mdABloques(md, tipo));
  if (tipo !== "carta") {
    const barra = document.createElement("div");
    barra.className = "fila editor-barra";
    barra.setAttribute("role", "toolbar");
    barra.setAttribute("aria-label", "Formato");
    const orden = (texto, alPulsar) => {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "secundario";
      b.textContent = texto;
      b.addEventListener("mousedown", (e) => e.preventDefault());   // el foco y la selección se quedan en el texto
      b.addEventListener("click", () => { area.focus(); alPulsar(); });
      barra.append(b);
    };
    orden("Negrita", () => document.execCommand("bold"));
    orden("Lista", () => document.execCommand("insertUnorderedList"));
    orden("Título", () => {
      const sel = window.getSelection();
      const actual = sel.anchorNode && (sel.anchorNode.nodeType === 1 ? sel.anchorNode : sel.anchorNode.parentElement)?.closest("h2");
      document.execCommand("formatBlock", false, actual ? "p" : "h2");
    });
    caja.append(barra);
  }
  // Lo pegado entra como texto sin formato; sin negrita ni cursiva con el teclado donde no se ofrecen.
  area.addEventListener("paste", (e) => {
    e.preventDefault();
    document.execCommand("insertText", false, (e.clipboardData || window.clipboardData).getData("text/plain"));
  });
  area.addEventListener("keydown", (e) => {
    if (!(e.ctrlKey || e.metaKey)) return;
    const k = e.key.toLowerCase();
    if (k === "i" || k === "u" || (k === "b" && tipo === "carta")) e.preventDefault();
  });
  caja.append(area);
  return { caja, area, valor: () => bloquesAMd(bloquesDeDom(area, tipo), tipo) };
}

if (typeof module !== "undefined") module.exports = { mdABloques, bloquesAMd, partesDeMd, inlineAMd };
