"""D-177 (RF-1.7, RF-14.2): apta salvo un «no» concreto. El silencio vale; lo no leído queda pendiente."""
# ruff: noqa: F811 - las fixtures de pytest se importan y se reciben con el mismo nombre
import pytest
from sqlalchemy import text
from test_f1_t10_t15_api_ingesta import ajustes_prueba, app, cliente, entrar  # noqa: F401

from horma.flows.calificar_fuente import crear
from horma.llm.simulado import ProveedorSimulado
from horma.schemas.fuente import CalificacionFuente
from horma.tools import descargar, dominio
from horma.web.db import sesion_sistema
from horma.web.services import ingesta as servicio
from horma.web.services import ofertas as servicio_ofertas


def calificar(permite=None, copiar=False, condiciones=True, robots="", texto="Términos de uso."):
    prov = ProveedorSimulado([{"son_condiciones": condiciones, "permite_uso_automatizado": permite,
                               "prohibe_copiar": copiar, "requiere_clave": False, "motivos": ["m"]}])
    e = crear(proveedor=prov, descargador=lambda u: pytest.fail(u)).run(
        {"url": "https://portal.test/", "condiciones": texto, "robots": robots})
    return CalificacionFuente.model_validate(e["calificacion"])


def test_el_silencio_es_apto():
    c = calificar()
    assert c.apta and not c.pendiente_revisar and not c.prohibe_copiar


def test_prohibir_robots_o_que_el_robots_vete_no_es_apto():
    assert calificar(permite=False).apta is False
    assert calificar(permite=True, robots="User-agent: *\nDisallow: /").apta is False


def test_prohibir_copiar_es_apto_y_queda_anotado():
    c = calificar(copiar=True)
    assert c.apta and c.prohibe_copiar


def test_si_lo_leido_no_son_las_condiciones_queda_pendiente():
    c = calificar(condiciones=False)
    assert c.apta is False and c.pendiente_revisar
    sin = calificar(texto="")  # no se encontraron: tampoco es silencio
    assert sin.apta is False and sin.pendiente_revisar


def test_tos_no_casa_dentro_de_otra_palabra_ni_se_toman_archivos():
    html = ('<a href="/jobs/controller-de-datos">Controller de datos</a>'
            '<a href="/informe_contratos.zip">Condiciones</a><a href="/calendario-eventos">Eventos</a>')
    assert descargar.enlace_condiciones(html, "https://portal.test/") is None
    assert descargar.enlace_condiciones(html + '<a href="/tos">ToS</a>',
                                        "https://portal.test/") == "https://portal.test/tos"


def _fuente(motor, *, copiar=False, apta=True, licencia=False):
    with sesion_sistema(motor) as s:
        s.execute(text("update fuentes set activa=true, licencia_abierta=:l where nombre='arbeitnow'"),
                  {"l": licencia})
        web = s.execute(text("select web from fuentes where nombre='arbeitnow'")).scalar_one()
        s.execute(text("insert into calificaciones_fuente (url, dominio, estado, apta, prohibe_copiar) "
                       "values (:u, :d, 'hecha', :a, :c)"),
                  {"u": web, "d": dominio.registrable(web), "a": apta, "c": copiar})


def _texto_guardado(cliente, motor):
    r = servicio_ofertas.recibir(motor, "Auxiliar\n" + "x" * 3000, fuente="arbeitnow", id_externo="1")
    entrar(cliente)
    return cliente.get(f"/api/ofertas/{r['id']}/original").json()


@pytest.mark.bd
def test_prohibe_copiar_entra_de_fabrica_solo_como_extracto(cliente, motor_app):
    _fuente(motor_app, copiar=True)
    o = _texto_guardado(cliente, motor_app)
    assert o["sin_texto_completo"] and len(o["texto"]) <= servicio_ofertas.MAX_TEXTO_EXTRACTO
    assert servicio.empezar_ejecucion(motor_app, "arbeitnow", 5)["fuente"]["extracto"] is True


@pytest.mark.bd
def test_con_el_ajuste_en_texto_completo_entra_entera(cliente, motor_app):
    _fuente(motor_app, copiar=True)
    h = entrar(cliente)
    ruta = "/api/ingesta/ajustes/texto_si_prohiben_copiar"
    assert cliente.put(ruta, json={"valor": 0.5}, headers=h).status_code == 422
    assert cliente.put(ruta, json={"valor": 1}, headers=h).status_code == 204
    o = _texto_guardado(cliente, motor_app)
    assert not o["sin_texto_completo"] and len(o["texto"]) > 3000


@pytest.mark.bd
def test_el_dato_abierto_con_licencia_vale_sin_calificacion_apta(cliente, motor_app):
    _fuente(motor_app, apta=False, licencia=True, copiar=True)
    assert servicio.empezar_ejecucion(motor_app, "arbeitnow", 5)["fuente"]["extracto"] is False
    entrar(cliente)
    fuentes = cliente.get("/api/ingesta/resumen").json()["fuentes"]
    assert next(f for f in fuentes if f["nombre"] == "arbeitnow")["apta"] is True
