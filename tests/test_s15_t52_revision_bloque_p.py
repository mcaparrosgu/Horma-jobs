"""Spec 015 · T52: fallos del bloque P que encontró una revisión independiente (RF-15.13, 15.45, 15.47 y
15.50)."""
import contextlib
import copy
from types import SimpleNamespace

import pytest
from cryptography.fernet import Fernet
from sqlalchemy import text
from test_f2_t15_t19_api import app, archivos, entrar  # noqa: F401

from horma import config
from horma.tools.datos_delicados import neutralizar, neutralizar_dato
from horma.web import entidades
from horma.web.repositories import perfiles
from horma.web.services import cv, ideas_logros, perfil

NEUTRO = "una entidad social"


@pytest.fixture
def clave(monkeypatch):
    monkeypatch.setenv("HORMA_CLAVE_DATOS", Fernet.generate_key().decode())
    config.ajustes.cache_clear()
    yield
    config.ajustes.cache_clear()


# --- 1. catequista ------------------------------------------------------------------------------------------
@pytest.mark.parametrize("oficio", ["Catequista", "Catequistas"])
def test_catequista_es_voluntariado(oficio):
    linea = f"{oficio} en la Parroquia San Juan"
    assert neutralizar(linea) == (f"Voluntariado en {NEUTRO}", [linea])


@pytest.mark.parametrize("linea, queda", [
    ("Catequista, 2019-2021", f"Voluntariado en {NEUTRO}, 2019-2021"),
    ("- Catequista en una entidad social", f"- Voluntariado en {NEUTRO}"),
    ("Catequista de la Parroquia San Juan, 2019, con niños", f"Voluntariado de {NEUTRO}, 2019, con niños"),
    ("Catequista de primera comunión en la parroquia", f"Voluntariado en {NEUTRO}"),
    ("Parroquia San Juan, catequista, 2019", "Una entidad social, voluntariado, 2019"),
    ("Voluntaria como catequista en la Parroquia San Juan", f"Voluntaria en {NEUTRO}"),
    ("Voluntario catequista, 2019", f"Voluntario en {NEUTRO}, 2019"),
    ("Colaboré como catequista, 2019", f"Colaboré en {NEUTRO}, 2019"),
    ("Fui catequista en la parroquia", f"Hice voluntariado en {NEUTRO}"),
    ("Voluntaria en la Parroquia San Juan, formación de catequistas, 2019", f"Voluntaria en {NEUTRO}, 2019"),
])
def test_catequista_no_queda_escrito(linea, queda):
    assert neutralizar(linea) == (queda, [linea])
    assert neutralizar(queda) == (queda, [])


@pytest.mark.parametrize("linea, queda", [
    ("Catequista de niños de primera comunión, 2019", f"Voluntariado en {NEUTRO}, 2019"),
    ("Catequista, grupos de primera comunión, 2019", f"Voluntariado en {NEUTRO}, 2019"),
    ("Catequista (preparación para la confirmación), 2019", f"Voluntariado en {NEUTRO}, 2019"),
    ("Catequista de poscomunión 2019-2021", f"Voluntariado en {NEUTRO} 2019-2021"),
    ("Voluntaria catequista: sacramentos y bautismos, Cruz Roja", f"Voluntaria en {NEUTRO}, Cruz Roja"),
    ("Preparé bautismos como catequista, 2019", f"Voluntariado en {NEUTRO}, 2019"),
    ("Monitora y catequista, 2017", f"Monitora y voluntariado en {NEUTRO}, 2017"),
    ("Soy catequista desde 2015", f"Hago voluntariado en {NEUTRO} desde 2015"),
    ("Monitora catequista, 2017", ""),
])
def test_catequista_sin_sacramentos_ni_restos(linea, queda):
    assert neutralizar(linea) == (queda, [linea])
    assert neutralizar(queda) == (queda, [])


@pytest.mark.parametrize("linea", [
    "Administrativa: confirmación de pedidos, 2019",
    "Voluntaria: confirmación de asistencia en Cruz Roja",
])
def test_confirmacion_sin_catequista_no_se_toca(linea):
    assert neutralizar(linea) == (linea, [])


def test_sacramentos_en_otro_campo_del_mismo_dato():
    dato = {"puesto": "Catequista", "descripcion": "Grupos de primera comunión"}
    assert "comunión" not in str(neutralizar_dato(dato)[0])


def test_catequista_en_un_dato_no_repite_la_entidad():
    dato = {"puesto": "Catequista", "empresa": "Parroquia San Juan", "fechas": "2019"}
    assert neutralizar_dato(dato)[0] == {"puesto": "Voluntariado", "empresa": "Una entidad social",
                                         "fechas": "2019"}
    assert neutralizar_dato({"puesto": "Catequista"})[0] == {"puesto": f"Voluntariado en {NEUTRO}"}


# --- 2. nombre partido en dos líneas ------------------------------------------------------------------------
@pytest.mark.parametrize("texto", [
    "Voluntaria en la Asociación de Familiares\nde Enfermos de Alzheimer de Cádiz",
    "Voluntaria en la Asociación de Familiares de\nEnfermos de Alzheimer de Cádiz",
    "Voluntaria en la parroquia San\nJuan",
])
def test_nombre_partido_en_dos_lineas(texto):
    assert neutralizar(texto)[0] == f"Voluntaria en {NEUTRO}"
    assert neutralizar(texto)[1] == texto.split("\n")


def test_partido_en_dos_lineas_conserva_lo_demas():
    texto = ("Voluntariado\nAsociación de Familiares\nde Enfermos de Alzheimer, 2019\n"
             "banco de alimentos\nCruz Roja\n")
    assert neutralizar(texto)[0] == "Voluntariado\nUna entidad social, 2019\nbanco de alimentos\nCruz Roja\n"


# --- 3. entidades que se escapaban --------------------------------------------------------------------------
@pytest.mark.parametrize("entidad", [
    "ONG Stop Sida", "Autismo Sevilla", "ATELSAM, salud mental", "AECC", "la Asamblea de Vox",
    "las juventudes del PP", "la Federación de Sordos", "la Asociación ASEM de enfermedades neuromusculares",
])
def test_entidades_que_se_escapaban(entidad):
    linea = f"Voluntaria en {entidad}, 2019"
    assert neutralizar(linea) == (f"Voluntaria en {NEUTRO}, 2019", [linea])


@pytest.mark.parametrize("linea", [
    "Voluntaria: subí la participación 5 pp",
    "Voluntaria en un grupo de teatro (80 pp)",
    "Voluntaria dando apoyo a niños con autismo en un colegio",
    "Voluntaria en la asociación de vecinos, subida de 3 pp",
])
def test_siglas_cortas_sin_falsos_positivos(linea):
    assert neutralizar(linea) == (linea, [])


# --- 4. el nombre no se traga el resto ----------------------------------------------------------------------
@pytest.mark.parametrize("texto, esperado", [
    ("Voluntaria en la parroquia organicé el reparto de alimentos para 40 familias",
     f"Voluntaria en {NEUTRO} organicé el reparto de alimentos para 40 familias"),
    ("Voluntaria en Cáritas y monitora de tiempo libre en el Ayuntamiento de Getafe",
     f"Voluntaria en {NEUTRO} y monitora de tiempo libre en el Ayuntamiento de Getafe"),
    ("Voluntaria en la parroquia San José repartí comida", f"Voluntaria en {NEUTRO} repartí comida"),
    ("Voluntaria en Cáritas 40 horas al mes", f"Voluntaria en {NEUTRO} 40 horas al mes"),
])
def test_el_nombre_no_se_traga_el_resto(texto, esperado):
    assert neutralizar(texto)[0] == esperado


@pytest.mark.parametrize("linea", [
    "Voluntaria en los talleres de Partido Doble SL",
    "Voluntaria. Contable en Partido Doble, S.L.",
])
def test_una_sociedad_mercantil_no_es_un_partido(linea):
    assert neutralizar(linea) == (linea, [])


# --- 5. empleos que pierden el nombre -----------------------------------------------------------------------
@pytest.mark.parametrize("texto", [
    "Voluntariado\nCruz Roja\nTrayectoria profesional\nAdministrativa en CCOO\n",
    "Abogada en UGT. Colaboré con el área jurídica",
])
def test_el_empleo_conserva_el_nombre(texto):
    assert neutralizar(texto) == (texto, [])


def test_el_empleo_del_perfil_conserva_el_nombre():
    dato = {"puesto": "Abogada", "empresa": "UGT", "descripcion": "Colaboré con el área jurídica"}
    assert neutralizar_dato(dato) == (dato, False)


def test_colaborar_con_una_entidad_sigue_siendo_voluntariado():
    assert neutralizar("Colaboré en el reparto con Cáritas")[0] == f"Colaboré en el reparto con {NEUTRO}"


def test_un_campo_vacio_sigue_vacio():
    dato = {"puesto": "Voluntaria", "descripcion": ""}
    assert neutralizar_dato(dato) == (dato, False)


# --- 6. quitar el nombre borra también las copias con el nombre anterior ------------------------------------
class _Envios:
    """Una sesión con un solo envío: su copia del CV y los textos de su candidatura."""

    def __init__(self, copia: bytes, texto: str):
        self.copia, self.texto, self.borradas = copia, texto, []

    def execute(self, sql, params=None):
        sql = str(sql)
        if sql.startswith("update"):
            self.borradas.append(sql.split()[3])
            return None
        fila = (1, self.copia, self.texto) if "candidaturas" in sql else (1, self.copia)
        return SimpleNamespace(all=lambda: [fila] if "cv_pdf" in sql else [])


def _quitar(monkeypatch, sesion):
    monkeypatch.setattr(entidades, "guardados", lambda s: {"1": "cifrado de B"})
    monkeypatch.setattr(entidades, "nombres", lambda s: {"1": "Cáritas"})
    monkeypatch.setattr(entidades, "_escribir", lambda *a: None)
    entidades.quitar(sesion, 1, {"1"})


def test_la_copia_con_el_nombre_anterior_se_borra(monkeypatch, clave):
    from horma.tools.generar_pdf import generar_pdf

    copia = entidades.proteger(generar_pdf("Voluntaria en Parroquia San Juan", "CV"), True)
    sesion = _Envios(copia, f"Voluntaria en {NEUTRO} (1)")
    _quitar(monkeypatch, sesion)
    assert sesion.borradas == ["cv_pdf"]


def test_la_copia_de_otra_entidad_se_queda(monkeypatch, clave):
    from horma.tools.generar_pdf import generar_pdf

    copia = entidades.proteger(generar_pdf("Voluntaria en Cruz Roja", "CV"), True)
    sesion = _Envios(copia, f"Voluntaria en {NEUTRO} (2)")
    _quitar(monkeypatch, sesion)
    assert sesion.borradas == []


def test_el_nombre_se_busca_sin_distinguir_mayusculas(clave):
    from horma.tools.generar_pdf import generar_pdf

    assert entidades._lleva(generar_pdf("VOLUNTARIA EN CÁRITAS", "CV"), ["Cáritas"])


# --- 7. corregir nunca borra el dato anterior ---------------------------------------------------------------
def _experiencia(**campos):
    return {"puesto": "Administrativa", "empresa": "Gestoría Sol", "inicio": "2020", "fin": "2021",
            "descripcion": "Altas y bajas", "origen": {"fuente": "cv", "cv_id": 7, "fragmento": "x"},
            **campos}


def _sin_base(monkeypatch, datos: dict) -> dict:
    """`_nueva_version` sin base: aplica el cambio a `datos` y devuelve lo que diría."""
    def nueva(engine, usuaria_id, cambio, tambien=None):
        aviso = cambio(datos)
        return {"aviso": aviso} if aviso else {}

    monkeypatch.setattr(perfil, "_nueva_version", nueva)
    return datos


@pytest.mark.parametrize("puesto", [
    "Tramitaba el permiso de residencia de clientes",
    "Gestionaba los permisos de trabajo de clientes",
])
def test_tramitar_permisos_es_del_oficio(puesto):
    assert not perfil._sensible(puesto)


def test_el_permiso_propio_sigue_siendo_un_dato_delicado():
    assert perfil._sensible("Tramitando el permiso de residencia")


@pytest.mark.parametrize("campo", ["puesto", "descripcion"])
def test_al_corregir_con_un_dato_delicado_queda_lo_anterior(monkeypatch, campo):
    anterior = _experiencia()
    datos = _sin_base(monkeypatch, {"experiencias": [copy.deepcopy(anterior)]})
    nuevo = {k: v for k, v in _experiencia(**{campo: "Tengo TDAH"}).items() if k != "origen"}
    assert perfil.corregir(None, 1, "experiencias", 0, nuevo)["aviso"]
    assert len(datos["experiencias"]) == 1
    assert datos["experiencias"][0][campo] == anterior[campo]


def test_al_corregir_el_titular_queda_el_anterior(monkeypatch):
    anterior = {"valor": "Administrativa", "origen": {"fuente": "cv", "cv_id": 7, "fragmento": "x"}}
    datos = _sin_base(monkeypatch, {"titular": dict(anterior)})
    assert perfil.corregir(None, 1, "titular", None, {"valor": "Tengo TDAH"})["aviso"]
    assert datos["titular"] == anterior


def test_al_corregir_una_actividad_queda_la_anterior(monkeypatch):
    anterior = {"descripcion": "Coro del barrio", "inicio": "2020", "fin": "2021",
                "origen": {"fuente": "usuaria", "fragmento": "x"}}
    datos = _sin_base(monkeypatch, {"actividades": [dict(anterior)], "periodos_cubiertos": []})
    nuevo = {"descripcion": "Tengo TDAH", "inicio": "2020", "fin": "2021"}
    assert perfil.corregir(None, 1, "actividades", 0, nuevo)["aviso"]
    assert datos == {"actividades": [anterior], "periodos_cubiertos": []}


# --- 8. ideas para medirlo ----------------------------------------------------------------------------------
def test_ideas_no_manda_la_entidad_de_un_voluntariado(monkeypatch):
    visto = []

    def agente(entrada, proveedor=None):
        visto.append(entrada)
        return SimpleNamespace(preguntas=[])

    monkeypatch.setattr(ideas_logros, "sesion_de", lambda e, u: contextlib.nullcontext())
    monkeypatch.setattr(ideas_logros.repo, "guardadas", lambda s, c: None)
    monkeypatch.setattr(ideas_logros.repo, "guardar", lambda *a: None)
    monkeypatch.setattr(ideas_logros.presupuesto, "exigir", lambda *a: None)
    monkeypatch.setattr(ideas_logros.perfiles, "vigente", lambda s: None)
    monkeypatch.setattr(ideas_logros.servicio_contacto, "para_el_modelo", lambda s: {})
    monkeypatch.setattr(ideas_logros.contexto, "de_usuaria", lambda d: contextlib.nullcontext())
    monkeypatch.setattr(ideas_logros.IdeasLogros, "run", agente)
    ideas_logros.ideas(None, 1, "Voluntaria", "Reparto en la parroquia San Juan")
    assert visto[0].descripcion == f"Reparto en {NEUTRO}"


# --- 10. el nombre de un dato del CV se va con ese CV -------------------------------------------------------
def test_poner_el_nombre_no_olvida_de_que_cv_viene(monkeypatch):
    datos = _sin_base(monkeypatch, {"experiencias": [_experiencia(puesto="Voluntaria",
                                                                  empresa="Una entidad social")]})
    monkeypatch.setattr(perfil, "sesion_de", lambda e, u: contextlib.nullcontext())
    monkeypatch.setattr(entidades, "guardados", lambda s: {})
    perfil.poner_entidad(None, 1, "experiencias", 0, "Cáritas")
    origen = datos["experiencias"][0]["origen"]
    assert (origen["fuente"], origen["cv_id"]) == ("usuaria", 7)


def test_al_rehacer_no_pasa_lo_suyo_de_un_cv_borrado(monkeypatch):
    def dato(cv_id):
        return {"valor": str(cv_id), "origen": {"fuente": "usuaria", "cv_id": cv_id, "fragmento": "x"}}

    datos = {c: [] for c in ("experiencias", "formacion", "idiomas", "habilidades", "proyectos",
                             "certificaciones", "actividades")}
    datos |= {"otros": [dato(7), dato(8), dato(None)], "titular": dato(7), "resumen": None,
              "preguntas_pendientes": []}
    monkeypatch.setattr(perfiles, "vigente_de", lambda s, u: {})
    monkeypatch.setattr(perfiles, "perfil_modelo",
                        lambda f: SimpleNamespace(model_dump=lambda mode: copy.deepcopy(datos)))
    sesion = SimpleNamespace(execute=lambda *a: SimpleNamespace(scalars=lambda: [8]))   # los CV que quedan
    suyo = perfiles.lo_de_la_usuaria(sesion, 1)
    assert [x["valor"] for x in suyo["otros"]] == ["8", "None"]
    assert "titular" not in suyo


def test_al_borrar_un_cv_se_quitan_los_nombres_de_sus_datos(monkeypatch):
    def dato(n, cv_id):
        return {"empresa": f"{NEUTRO} ({n})", "origen": {"fuente": "usuaria", "cv_id": cv_id}}

    fila = {"datos": {"experiencias": [dato(1, 7), dato(2, 8)], "genero_puestos": None}}
    quitados = []
    monkeypatch.setattr(cv.perfiles, "vigente", lambda s: fila)
    monkeypatch.setattr(entidades, "quitar", lambda s, u, numeros, siguen: quitados.append(numeros))
    cv._quitar_nombres_de(None, 1, 7)
    assert quitados == [{"1"}]


# --- 11. el recuento cuenta como la entrevista --------------------------------------------------------------
def test_el_recuento_ve_en_las_respuestas_lo_que_ve_la_entrevista(monkeypatch):
    from horma import recuento_delicados as recuento

    sesion = SimpleNamespace(execute=lambda *a: SimpleNamespace(scalars=lambda: []))
    monkeypatch.setattr(recuento, "motor", lambda: None)
    monkeypatch.setattr(recuento, "sesion_de", lambda m, u: contextlib.nullcontext(sesion))
    monkeypatch.setattr(recuento.entrevista, "respuestas",
                        lambda s: [{"respuesta": "Estuve de baja dos meses"}])
    monkeypatch.setattr(recuento.perfiles, "vigente", lambda s: None)
    assert recuento.recuento(1)["respuestas"]["con_lineas_que_se_quitarian"] == 1


# --- con base -----------------------------------------------------------------------------------------------
@pytest.mark.bd
def test_al_borrar_el_cv_se_van_el_dato_y_su_nombre(app, motor_migrador, clave):  # noqa: F811
    c, h, u = entrar(app)
    ids = []
    for i, contenido in enumerate(("Camarera en Bar Sol, 2020-2023", "Cajera en Súper Luna, 2018-2019")):
        r = c.post("/api/cv", headers=h, files={"archivo": (f"cv{i}.md", contenido.encode())},
                   data={"clase": "fuente"})
        assert r.status_code == 201, r.text
        ids.append(r.json()["id"])
    datos = ('{"experiencias": [{"puesto": "Voluntaria", "empresa": "Una entidad social", '
             f'"inicio": "2019", "origen": {{"fuente": "cv", "cv_id": {ids[0]}, "fragmento": "x"}}}}]}}')
    with motor_migrador.begin() as m:
        m.execute(text("update perfiles set estado = 'hecha', datos = cast(:d as jsonb), cv_maestro = '' "
                       "where usuaria_id = :u and version = (select max(version) from perfiles "
                       "where usuaria_id = :u)"), {"d": datos, "u": u})
    r = c.put("/api/perfil/experiencias/0/entidad", headers=h, json={"nombre": "Cáritas"})
    assert r.status_code == 200, r.text
    assert c.delete(f"/api/cv/{ids[0]}", headers=h).status_code < 300
    with motor_migrador.connect() as m:
        consulta = text("select contacto->'entidades' from usuarias where id = :u")
        assert m.execute(consulta, {"u": u}).scalar_one() == {"1": None}
