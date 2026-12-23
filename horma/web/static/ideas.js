// «Ideas para medirlo» (spec 006, RF-10.14k; spec 016, RF-16.11), en Perfil y en la entrevista. Usa `perfilActual`,
// que declara cada pantalla.
function claveDeIdea(x, pregunta) {   // la misma pregunta del mismo puesto actualiza su respuesta, no la duplica
  let h = 5381;
  for (const ch of `${x.puesto}|${x.empresa || ""}|${pregunta}`) h = ((h * 33) ^ ch.codePointAt(0)) >>> 0;
  return `logro:${h.toString(36)}`;
}

async function mostrarIdeas(caja, indice) {
  if (caja.dataset.listo) { caja.hidden = !caja.hidden; return; }
  caja.dataset.listo = "1";
  const x = perfilActual?.experiencias?.[indice];
  const cuadros = [];   // [pregunta, cuadro de texto]: lo que escribe se guarda con «Añadir al CV» (D-301)
  const previas = {};
  const guardadas = await api("/api/entrevista");
  if (guardadas.ok) for (const r of guardadas.datos.respuestas) if (r.clave) previas[r.clave] = r.respuesta;
  const lista = (titulo, preguntas) => {
    const g = nodo("div", null, "grupo-avisos");
    g.append(nodo("h4", titulo, "etiqueta-mono"));
    const ul = nodo("ul", null, "lista");
    ul.append(...preguntas.map((p) => {
      const li = nodo("li");
      const area = nodo("textarea");
      area.rows = 2;
      area.maxLength = 5000;
      area.setAttribute("aria-label", `${TEXTOS.ideasRespuesta}: ${p}`);
      if (x?.puesto) area.value = previas[claveDeIdea(x, p)] || "";
      cuadros.push([p, area]);
      li.append(nodo("span", p), area);
      return li;
    }));
    g.append(ul);
    return g;
  };
  const anadir = () => {
    if (!x?.puesto) return;
    const b = nodo("button", TEXTOS.ideasAnadir);
    b.type = "button";
    const estado = nodo("p", null, "suave");
    estado.setAttribute("role", "status");
    b.addEventListener("click", async () => {
      const con = cuadros.filter(([, a]) => a.value.trim());
      if (!con.length) { estado.textContent = TEXTOS.ideasNadaQueGuardar; return; }
      b.disabled = true;
      let hechas = 0;
      for (const [pregunta, area] of con) {
        const r = await api("/api/entrevista/respuestas", { metodo: "POST", cuerpo: {
          origen: "formulario", clave: claveDeIdea(x, pregunta), pregunta: `${x.puesto}${x.empresa ? ` en ${x.empresa}` : ""}: ${pregunta}`,
          respuesta: area.value } });
        if (!r.ok) { estado.textContent = r.motivo; break; }
        hechas += 1;
      }
      b.disabled = false;
      if (hechas === con.length) estado.textContent = TEXTOS.ideasGuardadas(hechas);
    });
    caja.append(b, estado);
  };
  caja.append(nodo("p", TEXTOS.ideasAviso, "suave"));
  const generales = await api("/api/perfil/ideas-logros/generales");
  if (generales.ok) caja.append(lista(TEXTOS.ideasGenerales, generales.datos.generales));
  if (!x?.puesto) return;
  const espera = nodo("p", TEXTOS.ideasCargando, "suave");
  caja.append(espera);
  const r = await api("/api/perfil/ideas-logros", { metodo: "POST", cuerpo: { cargo: x.puesto, descripcion: x.descripcion || "" } });
  espera.remove();
  if (r.ok && r.datos.del_puesto.length) caja.append(lista(TEXTOS.ideasDelPuesto(x.empresa), r.datos.del_puesto));
  else caja.append(nodo("p", r.ok ? TEXTOS.ideasSinPuesto : r.motivo, "suave"));
  anadir();
}
