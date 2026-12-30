"""017, T24 (RF-17.43): lo que ve la usuaria mientras hay ofertas en un lote. `GET /api/uso` dice cuántas siguen
sin compatibilidad dentro del lote y `textos.js` monta el texto bajo la lista. Base real; nada llama al modelo."""
# ruff: noqa: E501, F811 - nombres largos, SQL en línea y fixtures importadas
import json
import shutil
import subprocess
from pathlib import Path

import pytest
from test_f3_t14_t17_api import app, archivos, entrar  # noqa: F401
from test_s17_t06_sin_margen import _lista, _sql

TEXTOS_JS = Path(__file__).resolve().parent.parent / "horma" / "web" / "static" / "textos.js"


def _js(expresion: str) -> object:
    guion = ("const fs=require('fs');"
             f"eval(fs.readFileSync({str(TEXTOS_JS)!r},'utf8')+';globalThis.r=({expresion});');"
             "console.log(JSON.stringify(globalThis.r));")
    r = subprocess.run(["node", "-e", guion], capture_output=True, text=True, check=True, encoding="utf-8")
    return json.loads(r.stdout)


def _lote(motor, u, tandas, huella="h1"):
    _sql(motor, "insert into tareas (usuaria_id, tipo, entidad_id, estado, tope_coste, tope_reintentos, sola, lote) "
                "values (:u, 'puntuar_lote', :u, 'en_lote', 1, 1, true, cast(:l as jsonb))",
         u=u, l=json.dumps({"id": "lote-1", "ofertas": tandas, "estimado": 0.02, "huella": huella, "version": 1}))


@pytest.mark.bd
def test_uso_cuenta_las_ofertas_del_lote_que_siguen_sin_compatibilidad(app, motor_app, motor_migrador):
    c, h, u, _ = _lista(app, motor_app, motor_migrador)
    assert c.get("/api/uso").json()["en_lote"] == 0
    ids = [i for (i,) in _sql(motor_migrador, "insert into ofertas (texto_crudo, huella, titulo, empresa, estado, usuaria_id, "
                                              "fantasma, fraude) select 't', md5(g::text), 'x', 'y', 'procesada', null, false, false "
                                              "from generate_series(1, 5) g returning id")]
    _lote(motor_migrador, u, [ids[:3], ids[3:]])
    assert c.get("/api/uso").json()["en_lote"] == 5
    # las que ya tienen compatibilidad con ese perfil no cuentan (las 10 en vivo al abrir)
    _sql(motor_migrador, "insert into matches (usuaria_id, oferta_id, perfil_version, nota, condiciones, explicacion, "
                         "cita_perfil, cita_oferta, retirada, huella_perfil) values (:u, :o, 1, 80, 'alto', 'x', 'y', 'z', false, 'h1')",
         u=u, o=ids[0])
    assert c.get("/api/uso").json()["en_lote"] == 4
    _sql(motor_migrador, "update tareas set estado = 'hecha', lote = null")
    assert c.get("/api/uso").json()["en_lote"] == 0   # al volver, desaparece


def _datos(en_lote=0, agotado=False, margen=None):
    return json.dumps({"plan": "pase", "margen": margen, "puntuar_sola_agotado": agotado, "en_lote": en_lote})


@pytest.mark.skipif(shutil.which("node") is None, reason="node no está instalado")
@pytest.mark.parametrize("datos,pendientes,texto", [
    (_datos(26), 26, "Estamos puntuando 26 ofertas más: suelen estar en una hora. Para ver ya la compatibilidad de una, ábrela y pulsa «Puntuar ahora»."),
    (_datos(1), 1, "Estamos puntuando 1 oferta más: suele estar en una hora. Para ver ya su compatibilidad, ábrela y pulsa «Puntuar ahora»."),
    (_datos(26, agotado=True), 30, "Estamos puntuando 26 ofertas más: suelen estar en una hora. Para ver ya la compatibilidad de una, ábrela y pulsa «Puntuar ahora»."),
    (_datos(0, agotado=True), 5, "Mañana puntuamos más ofertas. Para ver ya la compatibilidad de una, ábrela y pulsa «Puntuar ahora»."),
    (_datos(0, agotado=True), 0, ""),
    (_datos(0), 5, ""),
    (_datos(0, agotado=True, margen="dia"), 5, ""),
])
def test_el_texto_bajo_la_lista(datos, pendientes, texto):
    assert _js(f"textoBajoLaLista({datos}, {pendientes})") == texto
    assert _js("textoBajoLaLista(null, 3)") == ""
