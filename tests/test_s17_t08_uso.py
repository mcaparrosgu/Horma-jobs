"""017, T08 (RF-17.14 a 17.19, 17.22, 17.24b): `GET /api/uso` y los textos que salen de él. Base real; nada
llama al modelo. Los textos se prueban en `textos.js` con node, que es donde se montan."""
import json
import shutil
import subprocess
from datetime import timedelta
from pathlib import Path

# ruff: noqa: E501, F811 - nombres largos, SQL en línea y fixtures importadas
import pytest
from test_f3_t14_t17_api import app, archivos, entrar  # noqa: F401
from test_s17_t06_sin_margen import _hoy, _lista, _pedir, _sin_cupo, _sin_dia, _sql

TEXTOS_JS = Path(__file__).resolve().parent.parent / "horma" / "web" / "static" / "textos.js"


def _uso(c):
    r = c.get("/api/uso")
    assert r.status_code == 200
    return r.json()


def _gastadas(motor, u, del_pase=0, de_paquete=0):
    _sql(motor, "insert into consumo (usuaria_id, periodo_desde, del_pase, de_paquete) "
         "values (:u, (select desde from pases where usuaria_id = :u and hasta > now() order by desde limit 1), :p, :q)", u=u, p=del_pase, q=de_paquete)


def _paquete(motor, u):
    _sql(motor, "insert into paquetes (usuaria_id, candidaturas, origen) values (:u, 5, 'compra')", u=u)


@pytest.mark.bd
def test_con_16_de_20_quedan_pocas_y_no_lleva_importes(app, motor_app, motor_migrador):
    c, h, u, _ = _lista(app, motor_app, motor_migrador)
    _gastadas(motor_migrador, u, del_pase=16)
    d = _uso(c)
    assert (d["plan"], d["aviso"], d["compra"], d["margen"]) == ("pase", "quedan_pocas", None, None)
    assert (d["candidaturas"]["usadas"], d["candidaturas"]["total"], d["candidaturas"]["quedan"]) == (16, 20, 4)
    assert d["candidaturas"]["pase_hasta"] and d["puntuar_ahora"] is True
    assert "usd" not in json.dumps(d).lower() and "tope" not in json.dumps(d).lower()


@pytest.mark.bd
def test_con_las_20_gastadas_y_sin_paquete_estan_agotadas_y_con_paquete_no(app, motor_app, motor_migrador):
    c, h, u, _ = _lista(app, motor_app, motor_migrador)
    _gastadas(motor_migrador, u, del_pase=20)
    assert _uso(c)["aviso"] == "agotadas"
    _paquete(motor_migrador, u)
    d = _uso(c)
    assert (d["aviso"], d["candidaturas"]["paquete"], d["candidaturas"]["quedan"]) == (None, 5, 5)


@pytest.mark.bd
def test_el_gratuito_sin_nada_y_con_el_pase_acabado(app, motor_app, motor_migrador):
    c, h, u, _ = _lista(app, motor_app, motor_migrador)
    _sql(motor_migrador, "update pases set desde = now() - interval '31 days', hasta = now() - interval '1 day'")
    d = _uso(c)
    assert (d["plan"], d["aviso"], d["puntuar_ahora"]) == ("gratuito", "sin_plan", False)
    assert d["candidaturas"]["pase_acabo"] == str(_hoy(motor_migrador) - timedelta(days=1))
    assert d["candidaturas"]["pase_hasta"] is None
    _paquete(motor_migrador, u)
    d = _uso(c)
    assert (d["aviso"], d["puntuar_ahora"], d["candidaturas"]["quedan"]) == (None, True, 5)


@pytest.mark.bd
def test_sin_margen_del_dia_se_ve_aunque_no_haya_nada_por_puntuar(app, motor_app, motor_migrador):
    c, h, u, _ = _lista(app, motor_app, motor_migrador)
    _sin_dia(motor_migrador)
    d = _uso(c)
    assert (d["aviso"], d["margen"], d["puntuar_ahora"]) == ("dia", "dia", False)
    assert d["vuelve"] == str(_hoy(motor_migrador) + timedelta(days=1))


@pytest.mark.bd
def test_las_guardadas_se_preguntan_al_volver_a_tener_candidaturas(app, motor_app, motor_migrador):
    c, h, u, ids = _lista(app, motor_app, motor_migrador, 4)
    _sin_cupo(motor_migrador)
    for o in ids:
        assert _pedir(c, h, o, esperar=True).json()["espera"] == "guardada"
    assert _uso(c)["guardadas"] is None  # aún no tiene candidaturas
    _sql(motor_migrador, "update ofertas set cerrada_en = now() where id = :i", i=ids[0])
    _sql(motor_migrador, "update planes set candidaturas_periodo = 20 where clave = 'pase'")
    assert _uso(c)["guardadas"] == {"total": 4, "abiertas": 3}
    tarjetas = [t for col in c.get("/api/candidaturas").json()["columnas"] for t in col["candidaturas"]]
    assert {t["espera"] for t in tarjetas} == {"guardada"}


def _js(expresion: str) -> object:
    guion = ("const fs=require('fs');"
             f"eval(fs.readFileSync({str(TEXTOS_JS)!r},'utf8')+';globalThis.r=({expresion});');"
             "console.log(JSON.stringify(globalThis.r));")
    r = subprocess.run(["node", "-e", guion], capture_output=True, text=True, check=True, encoding="utf-8")
    return json.loads(r.stdout)


def _datos(aviso=None, plan="pase", usadas=12, quedan=8, paquete=0, margen=None, vuelve=None, acabo=None):
    return json.dumps({"plan": plan, "aviso": aviso, "margen": margen, "vuelve": vuelve, "candidaturas": {
        "usadas": usadas, "total": 20, "quedan": quedan, "paquete": paquete,
        "pase_hasta": "2027-01-07" if plan == "pase" else None, "pase_acabo": acabo}})


@pytest.mark.skipif(shutil.which("node") is None, reason="node no está instalado")
@pytest.mark.parametrize("datos,lineas", [
    (_datos(), ["Candidaturas de tu pase: 12 de 20. Tu pase acaba el 7 de enero."]),
    (_datos(paquete=3, quedan=11), ["Candidaturas de tu pase: 12 de 20. Tu pase acaba el 7 de enero.",
                                    "Y 3 de tu paquete, que no caducan."]),
    (_datos("quedan_pocas", usadas=16, quedan=4), ["Te quedan 4 candidaturas. Tu pase acaba el 7 de enero."]),
    (_datos("agotadas", usadas=20, quedan=0), ["Has usado las 20 candidaturas de tu pase. Todo lo que has hecho sigue aquí."]),
    (_datos(plan="gratuito", paquete=3, quedan=3), ["Te quedan 3 candidaturas de tu paquete. No caducan."]),
    (_datos("sin_plan", plan="gratuito", quedan=0, acabo="2027-01-07"),
     ["Tu pase acabó el 7 de enero. Todo lo que has hecho sigue aquí.",
      "Preparamos tu CV y tu carta para cada oferta, con la cita de cada línea. Mira un ejemplo."]),
])
def test_el_contador_dice_candidaturas_y_fechas(datos, lineas):
    assert _js(f"lineasDeUso({datos})") == lineas


@pytest.mark.skipif(shutil.which("node") is None, reason="node no está instalado")
def test_el_boton_y_los_avisos_sin_margen():
    boton = "botonDePreparar"
    assert _js(f"{boton}({_datos('dia', margen='dia', vuelve='2026-12-11')})") == "Preparar mañana"
    assert _js(f"{boton}({_datos('agotadas')})") == "Guardar oferta"
    assert _js(f"{boton}({_datos('periodo', margen='periodo', vuelve='2027-01-07')})") == "Guardar oferta"
    assert _js(f"{boton}({_datos('periodo', plan='gratuito', margen='periodo', vuelve='2027-01-01')})") == "Guardar para enero"
    assert _js(f"{boton}({_datos('quedan_pocas')})") == "Preparar candidatura"
    assert _js(f"textoDeMargen({_datos(margen='dia', vuelve='2026-12-11')})") == \
        "Hoy ya hemos trabajado todo lo posible para ti. Mañana seguimos."
    assert _js(f"textoDeMargen({_datos(margen='periodo', vuelve='2027-01-07')})") == \
        "Con tu pase ya hemos trabajado todo lo posible para ti. Tu pase acaba el 7 de enero. Todo lo que has hecho sigue aquí."
    assert _js(f"textoDeMargen({_datos(plan='gratuito', margen='periodo', vuelve='2027-01-01')})") == \
        "Este mes ya hemos trabajado todo lo posible para ti. Seguimos el 1 de enero. Todo lo que has hecho sigue aquí."
    assert _js(f"textoDePerfilAplazado({_datos(margen='periodo', vuelve='2027-01-07')})") == \
        "Tus archivos están guardados; rehacemos tu perfil el 7 de enero."
