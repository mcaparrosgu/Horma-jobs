"""T53 (RF-14.16b, D-228): «sin copiar»: se analiza el texto entero y no se guarda ni él ni un extracto."""
# ruff: noqa: F811 - las fixtures de pytest se importan y se reciben con el mismo nombre
import pytest
from sqlalchemy import text
from test_f1_t10_t15_api_ingesta import ajustes_prueba, app, cliente, entrar  # noqa: F401
from test_s14_regla_abierta import _fuente

from horma.schemas.oferta import Auditoria, Oferta
from horma.schemas.taxonomia import Taxonomia
from horma.web.db import sesion_sistema
from horma.web.repositories import ofertas as repo
from horma.web.services import ingesta as servicio
from horma.web.services import ofertas as servicio_ofertas

pytestmark = pytest.mark.bd
CABECERA = "Auxiliar administrativo\nEmpresa: Acme\nURL: https://acme.test/1\nPublicada: 2026-12-01\n\n"
TEXTO = CABECERA + "Buscamos auxiliar. Sueldo 20.000 euros brutos al año. " + "x" * 3000


def analisis():
    return Oferta(titulo="Auxiliar administrativo", empresa="Acme", requisitos=["Excel"],
                  auditoria=Auditoria(fantasma=False, motivos_fantasma=[], fraude=False, senales_fraude=[],
                                      dominio_empresa=None, empresa_validada=None, salario_publicado=False,
                                      salario_rango=None, frase_pedir_salario=None),
                  taxonomia=Taxonomia(sector="otros", familia="otros", nivel="sin_especificar", stack=[]))


def recibir(motor, texto=TEXTO):
    return servicio_ofertas.recibir(motor, texto, fuente="arbeitnow", id_externo="1",
                                    url="https://acme.test/1")


def analizar(motor, oferta_id):
    with sesion_sistema(motor) as s:
        repo.guardar(s, oferta_id, analisis(), [("titulo", "Auxiliar administrativo")])


def fila(motor, oferta_id):
    with sesion_sistema(motor) as s:
        return dict(s.execute(text(
            "select o.*, (select count(*) from origen where entidad='oferta' and entidad_id=o.id) as citas "
            "from ofertas o where o.id=:i"), {"i": oferta_id}).mappings().one())


def test_el_ingestor_lee_el_texto_entero(motor_app):
    _fuente(motor_app, copiar=True)
    assert servicio.empezar_ejecucion(motor_app, "arbeitnow", 5)["fuente"]["extracto"] is False


def test_el_texto_dura_hasta_el_analisis_y_nunca_se_ensena(cliente, motor_app):
    _fuente(motor_app, copiar=True)
    oid = recibir(motor_app)["id"]
    antes = fila(motor_app, oid)
    assert antes["texto_crudo"] == TEXTO and antes["sin_copiar"] and antes["sin_texto_completo"]
    entrar(cliente)
    assert cliente.get(f"/api/ofertas/{oid}/original").json()["texto"] == ""

    analizar(motor_app, oid)
    despues = fila(motor_app, oid)
    assert despues["texto_crudo"] == "" and despues["citas"] == 0
    assert despues["huella"] == antes["huella"] and despues["huella_analisis"]
    o = cliente.get(f"/api/ofertas/{oid}/original").json()
    assert o["sin_copiar"] and o["texto"] == "" and o["empresa"] == "Acme"
    with sesion_sistema(motor_app) as s:  # el matcher puntúa con el análisis
        assert repo.completas(s, [oid])[oid].requisitos == ["Excel"]


def test_si_el_analisis_falla_tampoco_queda_el_texto(motor_app):
    _fuente(motor_app, copiar=True)
    oid = recibir(motor_app)["id"]
    with sesion_sistema(motor_app) as s:
        repo.marcar_error(s, oid, "falló")
    assert fila(motor_app, oid)["texto_crudo"] == ""


def test_un_cambio_en_la_web_se_detecta_por_la_huella(motor_app):
    _fuente(motor_app, copiar=True)
    oid = recibir(motor_app)["id"]
    analizar(motor_app, oid)
    assert "cambiada" not in recibir(motor_app)
    recibir(motor_app, TEXTO.replace("2026-12-01", "2026-12-02"))  # solo la fecha: ni texto ni reanálisis
    f = fila(motor_app, oid)
    assert f["texto_crudo"] == "" and f["analisis"] == "hecho" and f["huella"] != repo.huella(TEXTO)
    recibir(motor_app, TEXTO.replace("auxiliar", "contable"))
    f = fila(motor_app, oid)
    assert "contable" in f["texto_crudo"] and f["analisis"] == "pendiente"


def test_las_ya_guardadas_pierden_el_texto_al_calificar_sin_copiar(motor_app):
    _fuente(motor_app)  # apta con texto completo
    oid = recibir(motor_app)["id"]
    analizar(motor_app, oid)
    pendiente = servicio_ofertas.recibir(motor_app, TEXTO + " otra", fuente="arbeitnow", id_externo="2")["id"]
    with sesion_sistema(motor_app) as s:
        web = s.execute(text("select web from fuentes where nombre='arbeitnow'")).scalar_one()
    servicio.calificar_a_mano(motor_app, web, "Sus condiciones solo prohíben copiar.", prohibe_copiar=True)
    assert fila(motor_app, oid)["texto_crudo"] == "" and fila(motor_app, oid)["citas"] == 0
    p = fila(motor_app, pendiente)
    assert p["sin_copiar"] and p["texto_crudo"]  # se borra al analizarse


def test_sale_el_ajuste_de_texto_si_prohiben_copiar(cliente, motor_app):
    h = entrar(cliente)
    r = cliente.put("/api/ingesta/ajustes/texto_si_prohiben_copiar", json={"valor": 1}, headers=h)
    assert r.status_code == 404
    claves = [a["clave"] for a in cliente.get("/api/ingesta/resumen").json()["ajustes"]]
    assert "texto_si_prohiben_copiar" not in claves


def test_las_guardadas_antes_de_la_regla_se_limpian_al_cerrar_la_siguiente_pasada(motor_app):
    _fuente(motor_app)
    oid = recibir(motor_app)["id"]
    analizar(motor_app, oid)
    with sesion_sistema(motor_app) as s:  # calificada «sin copiar» antes de que existiera la marca
        s.execute(text("update calificaciones_fuente set prohibe_copiar=true"))
    ejecucion = servicio.empezar_ejecucion(motor_app, "arbeitnow", 5)["ejecucion"]
    servicio.cerrar_ejecucion(motor_app, ejecucion["id"], recibidas=0, nuevas=0, repetidas=0, errores=0,
                              motivo=None)
    assert fila(motor_app, oid)["texto_crudo"] == ""


def test_una_oferta_anterior_que_vuelve_cambiada_ya_no_ensena_su_texto(cliente, motor_app):
    _fuente(motor_app)
    oid = recibir(motor_app)["id"]
    analizar(motor_app, oid)
    with sesion_sistema(motor_app) as s:
        s.execute(text("update calificaciones_fuente set prohibe_copiar=true"))
    recibir(motor_app, TEXTO.replace("auxiliar", "contable"))
    entrar(cliente)
    assert cliente.get(f"/api/ofertas/{oid}/original").json()["texto"] == ""
