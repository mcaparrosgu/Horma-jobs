"""017, T08b (RF-17.16c): la candidatura de ejemplo es un archivo fijo que se pinta en solo lectura.
Sin modelo, sin tareas y sin filas."""
import json
import re
from pathlib import Path

ESTATICOS = Path(__file__).resolve().parent.parent / "horma" / "web" / "static"
EJEMPLO = json.loads((ESTATICOS / "ejemplo" / "candidatura.json").read_text(encoding="utf-8"))


def test_es_una_persona_y_una_oferta_inventadas_y_no_lleva_datos_de_contacto():
    todo = json.dumps(EJEMPLO, ensure_ascii=False)
    assert "Inventada" in EJEMPLO["oferta"]["empresa"]
    assert not re.search(r"[\w.]+@\w+\.\w+|\b[6789]\d{8}\b|\b\d{8}[A-Z]\b|linkedin\.com", todo, flags=re.I)
    assert EJEMPLO["cv_contenido"] and EJEMPLO["carta_contenido"]


def test_cada_linea_del_cv_lleva_su_cita():
    citadas = {t["frase"] for t in EJEMPLO["cv_traza"]}
    lineas = [x.lstrip("-# ").strip() for x in EJEMPLO["cv_contenido"].splitlines() if x.startswith("- ")]
    assert lineas and set(lineas) <= citadas
    assert all(t["fragmento"] for t in EJEMPLO["cv_traza"] + EJEMPLO["carta_traza"])


def test_la_pantalla_lo_ensena_en_solo_lectura_y_con_su_aviso():
    js = (ESTATICOS / "candidatura.js").read_text(encoding="utf-8")
    pintar = js[js.index("async function pintarEjemplo()"):]
    pintar = pintar[:pintar.index("\n}\n")]
    assert "/static/ejemplo/candidatura.json" in pintar and "api(" not in pintar
    for boton in ("aprobar()", "descargas()", "borrarEsta()", "formularioCerrar()", "formularioEnviada()",
                  "eliminatorios()"):
        assert boton not in pintar, boton
    assert "citas()" in pintar
    textos = (ESTATICOS / "textos.js").read_text(encoding="utf-8")
    assert "Esto es un ejemplo, con una persona y una oferta inventadas." in textos


def test_las_citas_van_en_su_apartado_tambien_en_las_reales():
    js = (ESTATICOS / "candidatura.js").read_text(encoding="utf-8")
    pintar = js[js.index("function pintar() {"):js.index("async function cargar()")]
    assert 'documento("Carta de presentación", "carta_contenido"), citas()' in pintar   # después, no dentro
