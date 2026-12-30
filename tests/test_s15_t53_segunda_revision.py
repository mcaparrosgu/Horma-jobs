"""Spec 015 · T53: fallos del bloque P que encontró una segunda revisión (RF-15.13, 15.45, 15.47 y 15.50)."""
import contextlib
import copy
import json
import re
import shutil
import subprocess
import time
from pathlib import Path
from types import SimpleNamespace

import pytest
from cryptography.fernet import Fernet
from sqlalchemy import text
from test_f2_t15_t19_api import app, archivos, entrar  # noqa: F401
from test_s15_t52_revision_bloque_p import _sin_base

from horma import config
from horma.tools.datos_delicados import filtrar, limpiar, neutralizar
from horma.tools.generar_pdf import generar_pdf
from horma.web import entidades
from horma.web.services import cv, perfil

NEUTRO = "una entidad social"
# Con estos rellenos, una expresión cuadrática tarda segundos; una lineal, milésimas.
HUECOS = [" ", "\xa0", "\t", " ,", "a"]
ENTRADAS = ["Voluntaria en la asociacion", "Voluntaria en Caritas", "Voluntaria en Caritas y", "baja por x",
            "Voluntaria en la asociacion de VIH"]


# --- 1. tiempo ----------------------------------------------------------------------------------------------
@pytest.mark.parametrize("hueco", HUECOS)
@pytest.mark.parametrize("entrada", ENTRADAS)
def test_los_huecos_largos_no_se_comen_el_tiempo(entrada, hueco):
    texto = entrada + hueco * (20_000 // len(hueco)) + "x"
    antes = time.perf_counter()
    limpiar(texto)
    filtrar(texto, contado=True)
    assert time.perf_counter() - antes < 2   # medido: 0,5 s; lo cuadrático, más de 10


def test_un_cv_largo_se_limpia_en_menos_de_un_segundo():
    cv = ("Ana Pérez\n\nEXPERIENCIA\nCamarera en Bar Sol, 2020-2023\n- Atención en sala y cierre de caja\n\n"
          "VOLUNTARIADO\nVoluntaria en la parroquia San Juan, 2019, reparto de alimentos\n\n") * 150
    antes = time.perf_counter()
    limpiar(cv[:28_000])
    assert time.perf_counter() - antes < 1


# Salidas anotadas con el código de antes: acotar los huecos no cambia el resultado.
@pytest.mark.parametrize("linea, esperado", [
    ("Voluntaria en Cáritas  ,  ,   catequesis", f"Voluntaria en {NEUTRO},  "),
    ("Voluntaria en Cáritas   |   reparto   -   salud mental", f"Voluntaria en {NEUTRO}|   reparto"),
    ("Voluntaria en Cáritas, , catequesis · comida ; sala", f"Voluntaria en {NEUTRO},  · comida ; sala"),
    ("Voluntaria en la parroquia  -  catequesis  ,, reparto", f"Voluntaria en {NEUTRO}  ,, reparto"),
])
def test_los_separadores_siguen_partiendo_igual(linea, esperado):
    assert neutralizar(linea)[0] == esperado


# --- 2. nombre que empieza en la línea siguiente ------------------------------------------------------------
@pytest.mark.parametrize("texto, esperado", [
    ("Voluntaria en el comedor social de\nLa Iglesia de San Antón",
     f"Voluntaria en el comedor social de {NEUTRO}"),
    ("Voluntaria en la biblioteca y\nparroquia", f"Voluntaria en la biblioteca y {NEUTRO}"),
])
def test_nombre_que_empieza_en_la_linea_siguiente(texto, esperado):
    assert neutralizar(texto) == (esperado, texto.split("\n"))


# --- 3. enumeraciones LGTBI ---------------------------------------------------------------------------------
@pytest.mark.parametrize("entidad", [
    "Asociación de Lesbianas, Gays, Transexuales y Bisexuales de Madrid",
    "la Federación de Lesbianas, Gais, Bisexuales, Transexuales e Intersexuales",
    "el Colectivo de Gays, Lesbianas y Bisexuales",
])
def test_la_enumeracion_entera_es_el_nombre(entidad):
    linea = f"Voluntaria en {entidad}, 2019"
    assert neutralizar(linea) == (f"Voluntaria en {NEUTRO}, 2019", [linea])


# --- 4. texto que se perdía ---------------------------------------------------------------------------------
@pytest.mark.parametrize("texto, esperado", [
    ("Voluntaria en Cáritas y Cruz Roja", f"Voluntaria en {NEUTRO} y Cruz Roja"),
    ("Voluntaria en la parroquia San Juan y Cruz Roja", f"Voluntaria en {NEUTRO} y Cruz Roja"),
    ("Voluntaria en Cáritas en Getafe", f"Voluntaria en {NEUTRO} en Getafe"),
    ("Voluntaria en Cáritas en el barrio de Usera", f"Voluntaria en {NEUTRO} en el barrio de Usera"),
    ("Voluntaria en Cáritas los sábados", f"Voluntaria en {NEUTRO} los sábados"),
    ("Voluntaria en Cáritas todos los domingos", f"Voluntaria en {NEUTRO} todos los domingos"),
    # lo que sigue al corte se vuelve a mirar: otra entidad no se escapa
    ("Voluntaria en Cáritas y CCOO", f"Voluntaria en {NEUTRO} y {NEUTRO}"),
    ("Voluntaria en Cáritas en la parroquia San Juan", f"Voluntaria en {NEUTRO} en {NEUTRO}"),
])
def test_lo_que_sigue_al_nombre_no_se_pierde(texto, esperado):
    assert neutralizar(texto)[0] == esperado


@pytest.mark.parametrize("entidad", [
    "la Parroquia de Jesús y María", "la parroquia San Juan y San Pablo",
    "la Asociación de Enfermos de Cáncer en Lucha", "la Asociación de Gays y Lesbianas",
])
def test_un_nombre_con_y_o_en_sigue_entero(entidad):
    assert neutralizar(f"Voluntaria en {entidad}, 2019")[0] == f"Voluntaria en {NEUTRO}, 2019"


# --- 5. gestionar permisos de otras personas ----------------------------------------------------------------
@pytest.mark.parametrize("linea", [
    "Gestión de trámites: permiso de residencia y NIE de clientes",
    "Gestión de documentación: NIE y pasaporte de usuarios",
    "Tramitación de expedientes: permisos de trabajo para trabajadores",
])
def test_los_tramites_de_clientes_no_se_quitan(linea):
    assert limpiar(linea) == (linea, [])
    assert not perfil._sensible(linea)


@pytest.mark.parametrize("linea", [
    "Gestión de trámites: permiso de residencia", "Gestión de mi NIE: permiso de residencia de clientes",
])
def test_su_propio_permiso_se_sigue_quitando(linea):
    assert limpiar(linea)[1] == [linea]


# --- 6. corregir un dato con nombre no olvida de qué CV viene -----------------------------------------------
def _voluntariado(cv_id=7, **campos):
    return {"puesto": "Voluntaria", "empresa": f"{NEUTRO} (1)", "inicio": "2019", "fin": "2020",
            "descripcion": "Reparto", "origen": {"fuente": "usuaria", "cv_id": cv_id, "fragmento": "x"},
            **campos}


def _sin_origen(dato):
    return {k: v for k, v in dato.items() if k != "origen"}


def test_corregir_un_dato_con_nombre_conserva_su_cv(monkeypatch):
    datos = _sin_base(monkeypatch, {"experiencias": [_voluntariado()]})
    perfil.corregir(None, 1, "experiencias", 0, _sin_origen(_voluntariado(descripcion="Reparto de comida")))
    assert datos["experiencias"][0]["origen"]["cv_id"] == 7


def test_corregir_una_actividad_con_nombre_conserva_su_cv(monkeypatch):
    anterior = {"descripcion": f"Coro en {NEUTRO} (1)", "inicio": "2019", "fin": None,
                "origen": {"fuente": "usuaria", "cv_id": 7, "fragmento": "x"}}
    datos = _sin_base(monkeypatch, {"actividades": [anterior], "periodos_cubiertos": []})
    nuevo = {"descripcion": f"Coro y teatro en {NEUTRO} (1)", "inicio": "2019"}
    perfil.corregir(None, 1, "actividades", 0, nuevo)
    assert datos["actividades"][0]["origen"]["cv_id"] == 7


def test_completar_con_una_respuesta_conserva_su_cv(monkeypatch):
    datos = _sin_base(monkeypatch, {"experiencias": [_voluntariado()],
                                    "preguntas_pendientes": [{"campo": "experiencias.Voluntaria.fechas"}]})
    perfil.responder(None, 1, 0, {"fin": "2021"})
    assert datos["experiencias"][0]["fin"] == "2021"
    assert datos["experiencias"][0]["origen"]["cv_id"] == 7


# --- 7. al borrar solo caen las copias que son de ese nombre ------------------------------------------------
class _Envios:
    """Una sesión con un solo envío: su copia del CV y el texto de su candidatura."""

    def __init__(self, copia: bytes, texto: str):
        self.copia, self.texto, self.borradas = copia, texto, []

    def execute(self, sql, params=None):
        sql = str(sql)
        if sql.startswith("update"):
            self.borradas.append(sql.split()[3])
            return None
        return SimpleNamespace(all=lambda: [(1, self.copia, self.texto)] if "cv_pdf" in sql else [])


@pytest.fixture
def clave(monkeypatch):
    monkeypatch.setenv("HORMA_CLAVE_DATOS", Fernet.generate_key().decode())
    config.ajustes.cache_clear()
    yield
    config.ajustes.cache_clear()


def _copia(texto: str) -> bytes:
    return entidades.proteger(generar_pdf(texto, "CV"), True)


def _quitar(monkeypatch, sesion, nombres: dict, siguen: str = "") -> int:
    monkeypatch.setattr(entidades, "guardados", lambda s: {n: "cifrado" for n in nombres})
    monkeypatch.setattr(entidades, "nombres", lambda s: nombres)
    monkeypatch.setattr(entidades, "_escribir", lambda *a: None)
    return entidades.quitar(sesion, 1, {"1"}, siguen)


def test_por_nombre_cae_si_nadie_mas_lo_lleva(monkeypatch, clave):
    sesion = _Envios(_copia("Voluntaria en Cáritas, 2019"), f"Voluntaria en {NEUTRO}")
    assert _quitar(monkeypatch, sesion, {"1": "Cáritas"}) == 0
    assert sesion.borradas == ["cv_pdf"]


@pytest.mark.parametrize("nombres, siguen", [
    ({"1": "Cáritas", "2": "cáritas"}, ""),                       # otro dato con permiso para el mismo
    ({"1": "Cáritas"}, '{"empresa": "Cáritas"}'),                 # un empleo que lo dice
])
def test_por_nombre_no_cae_si_otro_dato_lo_lleva(monkeypatch, clave, nombres, siguen):
    sesion = _Envios(_copia("Administrativa en Cáritas"), f"Voluntaria en {NEUTRO} (2)")
    _quitar(monkeypatch, sesion, nombres, siguen)
    assert sesion.borradas == []


def test_por_nombre_solo_la_palabra_completa(monkeypatch, clave):
    sesion = _Envios(_copia("Voluntariado de solidaridad"), "x")
    _quitar(monkeypatch, sesion, {"1": "Sol"})
    assert sesion.borradas == []


def test_lo_que_no_se_abre_se_queda_y_se_dice(monkeypatch, clave, caplog):
    ajena = Fernet(Fernet.generate_key()).encrypt(b"%PDF de otra clave con Caritas")
    sesion = _Envios(ajena, f"Voluntaria en {NEUTRO} (2)")
    assert _quitar(monkeypatch, sesion, {"1": "Cáritas"}) == 1
    assert sesion.borradas == []
    assert "no se ha podido abrir" in caplog.text and "Cáritas" not in caplog.text


def test_por_numero_cae_aunque_no_se_abra(monkeypatch, clave):
    ajena = Fernet(Fernet.generate_key()).encrypt(b"%PDF de otra clave")
    sesion = _Envios(ajena, f"Voluntaria en {NEUTRO} (1)")
    assert _quitar(monkeypatch, sesion, {"1": "Cáritas"}) == 0
    assert sesion.borradas == ["cv_pdf"]


def test_al_borrar_un_cv_no_se_tocan_los_numeros_que_siguen(monkeypatch):
    def dato(n, cv_id, empresa=None):
        return {"empresa": empresa or f"{NEUTRO} ({n})", "origen": {"fuente": "usuaria", "cv_id": cv_id}}

    fila = {"datos": {"experiencias": [dato(1, 7), dato(2, 7), dato(2, 8), dato(0, 8, "Bar Sol")]}}
    visto = []
    monkeypatch.setattr(cv.perfiles, "vigente", lambda s: fila)
    monkeypatch.setattr(entidades, "quitar", lambda s, u, numeros, siguen: visto.append((numeros, siguen)))
    cv._quitar_nombres_de(None, 1, 7)
    numeros, siguen = visto[0]
    assert numeros == {"1"} and "Bar Sol" in str(siguen)


def test_borrar_el_cv_dice_cuantas_copias_no_se_abren(monkeypatch, tmp_path):
    monkeypatch.setattr(cv, "sesion_de", lambda e, u: contextlib.nullcontext())
    monkeypatch.setattr(cv.repo, "uno", lambda s, i: {"clase": "carta", "ruta": "x"})
    monkeypatch.setattr(cv.repo, "eliminar", lambda s, i: True)
    monkeypatch.setattr(cv.repo_trazas, "borrar_todas", lambda s: 0)
    monkeypatch.setattr(cv, "_quitar_nombres_de", lambda s, u, i: 2)
    monkeypatch.setattr(cv.perfiles, "cvs_fuente", lambda s: [1])
    monkeypatch.setattr(cv, "carpeta", lambda: tmp_path)
    assert cv.eliminar(None, 1, 5) == {"id": 5, "copias_sin_abrir": 2}


# --- 8. el aviso antes de borrar un CV con nombre puesto ----------------------------------------------------
ESTATICOS = Path(__file__).parents[1] / "horma" / "web" / "static"


@pytest.mark.skipif(not shutil.which("node"), reason="sin node")
def test_la_pantalla_sabe_si_el_cv_se_lleva_un_nombre():
    js = (ESTATICOS / "perfil.js").read_text(encoding="utf-8")
    funcion = re.search(r"^function cvSeLlevaNombre\(.*?^}", js, re.M | re.S)[0]

    def dato(n, cv_id):
        return {"empresa": f"{NEUTRO} ({n})", "origen": {"fuente": "usuaria", "cv_id": cv_id}}

    datos = {"experiencias": [dato(1, 7), dato(2, 8), dato(3, 9), dato(3, 10)], "titular": None,
             "genero_puestos": "femenino"}
    llamadas = "[7, 8, 9].map((i) => cvSeLlevaNombre(p, {1: 'Cáritas', 3: 'CCOO'}, i))"
    guion = f"{funcion}\nconst p = {json.dumps(datos)};\nconsole.log(JSON.stringify({llamadas}))"
    salida = subprocess.run(["node", "-e", guion], capture_output=True, text=True, check=True).stdout
    assert json.loads(salida) == [True, False, False]


@pytest.mark.parametrize("clave_texto",
                         ["confirmarEliminarCvConNombre", "confirmarEliminarUltimoCvConNombre"])
def test_el_aviso_dice_que_se_borran_el_nombre_y_las_copias(clave_texto):
    textos = (ESTATICOS / "textos.js").read_text(encoding="utf-8")
    linea = next(x for x in textos.splitlines() if x.strip().startswith(f"{clave_texto}:"))
    assert "el nombre que pusiste y las copias enviadas que lo llevan" in linea
    assert f"TEXTOS.{clave_texto}" in (ESTATICOS / "perfil.js").read_text(encoding="utf-8")


# --- 9. tras «Quitar el nombre», sin número en pantalla -----------------------------------------------------
def test_un_nombre_quitado_no_ensena_su_numero(monkeypatch):
    datos = {"experiencias": [{"empresa": f"{NEUTRO} (1)"}, {"empresa": "Una entidad social (2)"}]}
    fila = {"cv_maestro": f"Voluntaria en {NEUTRO} (1)", "creado_en": None, "id": 3}
    origenes = [{"campo": "experiencias.0", "fragmento": f"{NEUTRO} (1)"}]
    monkeypatch.setattr(perfil, "sesion_de", lambda e, u: contextlib.nullcontext())
    monkeypatch.setattr(perfil.perfiles, "vigente", lambda s: fila)
    monkeypatch.setattr(perfil.perfiles, "ultima", lambda s: None)
    monkeypatch.setattr(perfil.perfiles, "origenes", lambda s, i: origenes)
    monkeypatch.setattr(perfil.perfiles, "perfil_modelo",
                        lambda f: SimpleNamespace(model_dump=lambda mode: copy.deepcopy(datos)))
    monkeypatch.setattr(perfil, "_estado_ultima", lambda *a: {})
    monkeypatch.setattr(perfil.repo_contacto, "ver", lambda s: SimpleNamespace(nombre=None))
    monkeypatch.setattr(entidades, "guardados", lambda s: {"1": None, "2": "cifrado"})
    monkeypatch.setattr(entidades, "nombres", lambda s: {"2": "Cáritas"})
    visto = perfil.ver(None, 1)
    assert [x["empresa"] for x in visto["perfil"]["experiencias"]] == [NEUTRO, "Una entidad social (2)"]
    assert visto["cv_maestro"] == f"Voluntaria en {NEUTRO}"
    assert visto["origenes"][0]["fragmento"] == NEUTRO


# --- con base -----------------------------------------------------------------------------------------------
@pytest.mark.bd
def test_quitar_el_nombre_corregir_y_borrar_el_cv(app, motor_migrador, clave):  # noqa: F811
    c, h, u = entrar(app)
    r = c.post("/api/cv", headers=h, files={"archivo": ("cv.md", b"Camarera en Bar Sol, 2020-2023")},
               data={"clase": "fuente"})
    assert r.status_code == 201, r.text
    cv_id = r.json()["id"]
    dato = {"puesto": "Voluntaria", "empresa": "Una entidad social", "inicio": "2019"}
    datos = {"experiencias": [{**dato, "origen": {"fuente": "cv", "cv_id": cv_id, "fragmento": "x"}}]}
    with motor_migrador.begin() as m:
        m.execute(text("update perfiles set estado = 'hecha', datos = cast(:d as jsonb), cv_maestro = '' "
                       "where usuaria_id = :u"), {"d": json.dumps(datos), "u": u})
    ruta = "/api/perfil/experiencias/0/entidad"
    assert c.put(ruta, headers=h, json={"nombre": "Cáritas"}).status_code == 200
    assert c.delete(ruta, headers=h).status_code == 200
    assert "(1)" not in json.dumps(c.get("/api/perfil").json()["perfil"])
    assert c.put(ruta, headers=h, json={"nombre": "Cáritas"}).status_code == 200
    r = c.patch("/api/perfil/datos", headers=h, json={"campo": "experiencias", "indice": 0, "dato": {
        **dato, "empresa": f"{NEUTRO} (2)", "descripcion": "Reparto"}})
    assert r.status_code < 300, r.text
    assert c.delete(f"/api/cv/{cv_id}", headers=h).json() == {"id": cv_id}
    with motor_migrador.connect() as m:
        consulta = text("select contacto->'entidades' from usuarias where id = :u")
        assert m.execute(consulta, {"u": u}).scalar_one() == {"1": None, "2": None}


@pytest.mark.parametrize("salto", ["\n", "\f"])   # un PDF puede traer miles de líneas vacías
def test_miles_de_lineas_vacias_no_se_comen_el_tiempo(salto):
    antes = time.perf_counter()
    limpiar("x" + salto * 8_000 + "y")
    assert time.perf_counter() - antes < 1


@pytest.mark.parametrize("trozo", ["Caritas y ", "Caritas, ", "parroquia en Getafe y "])
def test_muchas_entidades_en_una_linea_no_se_comen_el_tiempo(trozo):
    antes = time.perf_counter()
    limpiar("Voluntaria en " + trozo * (28_000 // len(trozo)))
    assert time.perf_counter() - antes < 1


# --- tercera revisión: la frase partida tras una preposición o un artículo ----------------------------------
CORTES = ["con", "para", "a", "al", "por", "un", "una"]


@pytest.mark.parametrize("corte", CORTES)
def test_la_frase_partida_tras_una_preposicion_sigue_en_la_linea_de_abajo(corte):
    texto = f"Voluntaria en tareas de apoyo {corte}\nCáritas"
    queda = {"al": "a ", "un": "", "una": ""}.get(corte, f"{corte} ")   # el artículo se va con el nombre
    assert neutralizar(texto)[0] == f"Voluntaria en tareas de apoyo {queda}{NEUTRO}"


@pytest.mark.parametrize("corte", CORTES)
def test_un_empleo_partido_tras_una_preposicion_no_cambia(corte):
    for texto in (f"Administrativa de apoyo {corte}\nCáritas", f"Recepcionista {corte}\nParroquia San Juan"):
        assert neutralizar(texto) == (texto, [])
