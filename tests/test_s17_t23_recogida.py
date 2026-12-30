"""017, T23 (RF-17.42, 17.44, 17.45 y 17.46): la recogida de los lotes de puntuar de las usuarias y la baja.
Base real, proveedor y cliente de lotes simulados: sin red y sin gasto."""
# ruff: noqa: F811, E501 - fixtures importadas
import json
from datetime import UTC, datetime

import pytest
from sqlalchemy import text
from test_f8_e_puntuar import app, entrar, matches, ofertas, perfil_hecho, usuaria  # noqa: F401

from horma.llm.proveedor import Respuesta
from horma.web.db import sesion_sistema
from horma.web.queue import lotes as tarea_lotes
from horma.web.queue import worker
from horma.web.repositories import lotes as repo_lotes
from horma.web.repositories import tareas as repo_tareas
from horma.web.services import cuenta

pytestmark = [pytest.mark.bd, pytest.mark.lotes]


class NoLlama:
    def generar(self, **kw):
        raise AssertionError("no debe llamar al modelo en vivo")


class Lotes:
    """Manda y, cuando `terminado`, devuelve una nota por oferta; `sin` son las peticiones que vuelven sin respuesta."""

    def __init__(self, terminado=True, sin=(), nota=85):
        self.enviados: list[list[dict]] = []
        self.terminado, self.sin, self.nota = terminado, set(sin), nota
        self.cancelados: list[str] = []
        self.borrados: list[str] = []

    def enviar(self, peticiones):
        self.enviados.append(peticiones)
        return f"lote-{len(self.enviados)}"

    def recoger(self, lote_id):
        if not self.terminado:
            return None
        salida = {}
        for p in self.enviados[int(lote_id.split("-")[1]) - 1]:
            if p["id"] in self.sin:
                salida[p["id"]] = None
                continue
            ids = [o["oferta_id"] for o in json.loads(p["usuario"])["ofertas"]]
            salida[p["id"]] = Respuesta(json.dumps(matches(ids, self.nota)), 1000, 400, factor=0.5)
        return salida

    def cancelar(self, lote_id):
        self.cancelados.append(lote_id)

    def borrar(self, lote_id):
        self.borrados.append(lote_id)
        return True

    def listar(self):
        return [(f"lote-{i + 1}", datetime(2026, 1, 1, tzinfo=UTC)) for i in range(len(self.enviados))]


def _sql(motor, sentencia, **datos):
    with motor.begin() as c:
        r = c.execute(text(sentencia), datos)
        return r.all() if r.returns_rows else None


@pytest.fixture
def con_lote(app, motor_app, motor_migrador):
    """Una usuaria con 40 ofertas y su lote ya enviado (tarea «en_lote»): 30 en la petición 0 y 10 en la 1."""
    entrar(app)
    u = usuaria(motor_migrador)
    perfil_hecho(motor_app, u)
    ids = ofertas(motor_migrador, 40)
    cliente = Lotes(terminado=False)
    with sesion_sistema(motor_app) as s:
        repo_tareas.encolar(s, u, "puntuar_lote", u, 1.0, 1, sola=True)
    assert worker.procesar_una(motor_app, NoLlama(), cliente_lotes=cliente) == "en_lote"
    return u, ids, cliente


def _notas(motor_migrador):
    return dict(_sql(motor_migrador, "select oferta_id, nota from matches"))


def test_al_volver_guarda_las_notas_cierra_la_tarea_con_lo_real_y_anota_el_lote(
        motor_app, motor_migrador, con_lote):
    u, ids, cliente = con_lote
    cliente.terminado = True
    cuenta_ = tarea_lotes.recoger_de_usuarias(motor_app, cliente, proveedor=NoLlama())
    assert cuenta_["guardadas"] == 40
    assert sorted(_notas(motor_migrador)) == sorted(ids)
    estado, lote, coste = _sql(motor_migrador, "select estado, lote, coste_acumulado from tareas")[0]
    assert estado == "hecha" and lote is None and float(coste) > 0   # lo real, no lo estimado
    assert _sql(motor_migrador, "select count(*) from llm_llamadas where tarea_id is not null")[0][0] == 2
    assert _sql(motor_migrador, "select lote_id, cancelar from lotes_por_borrar") == [("lote-1", False)]
    # otra vuelta no repite nada
    assert tarea_lotes.recoger_de_usuarias(motor_app, cliente, proveedor=NoLlama())["guardadas"] == 0


def test_sin_haber_vuelto_no_guarda_nada_y_la_tarea_sigue_en_lote(motor_app, motor_migrador, con_lote):
    _, _, cliente = con_lote
    tarea_lotes.recoger_de_usuarias(motor_app, cliente, proveedor=NoLlama())
    assert _notas(motor_migrador) == {}
    assert _sql(motor_migrador, "select estado from tareas") == [("en_lote",)]


def test_no_pisa_una_nota_que_ya_existe(motor_app, motor_migrador, con_lote):
    u, ids, cliente = con_lote
    version = _sql(motor_migrador, "select (lote ->> 'version')::int from tareas")[0][0]
    huella = _sql(motor_migrador, "select lote ->> 'huella' from tareas")[0][0]
    _sql(motor_migrador, "insert into matches (usuaria_id, oferta_id, perfil_version, nota, condiciones, "
                         "explicacion, cita_perfil, cita_oferta, retirada, huella_perfil) "
                         "values (:u, :o, :v, 12, 'alto', 'x', 'y', 'z', false, :h)",
         u=u, o=ids[0], v=version, h=huella)
    cliente.terminado = True
    tarea_lotes.recoger_de_usuarias(motor_app, cliente, proveedor=NoLlama())
    notas = _notas(motor_migrador)
    assert notas[ids[0]] == 12 and len(notas) == 40


def test_una_peticion_que_vuelve_sin_respuesta_deja_sus_ofertas_sin_puntuar(motor_app, motor_migrador, con_lote):
    _, ids, cliente = con_lote
    primera = {f for (f,) in _sql(motor_migrador, "select jsonb_array_elements_text(lote -> 'ofertas' -> 0)::int "
                                                  "from tareas")}
    cliente.terminado, cliente.sin = True, {"1"}
    cuenta_ = tarea_lotes.recoger_de_usuarias(motor_app, cliente, proveedor=NoLlama())
    assert cuenta_["guardadas"] == 30 and cuenta_["sin_nota"] == 10
    assert set(_notas(motor_migrador)) == primera and len(primera) == 30
    assert _sql(motor_migrador, "select estado from tareas") == [("hecha",)]   # sin error y sin repetir en vivo


def test_a_las_24_horas_sin_volver_quedan_sin_puntuar_y_el_lote_se_cancela(motor_app, motor_migrador, con_lote):
    _, _, cliente = con_lote
    _sql(motor_migrador, "update tareas set lote = jsonb_set(lote, '{enviado}', "
                         "to_jsonb((now() - interval '25 hours')::text))")
    assert tarea_lotes.recoger_de_usuarias(motor_app, cliente, proveedor=NoLlama())["caducadas"] == 1
    assert _notas(motor_migrador) == {}
    assert _sql(motor_migrador, "select estado, motivo_error from tareas") == [("hecha", None)]
    assert _sql(motor_migrador, "select lote_id, cancelar from lotes_por_borrar") == [("lote-1", True)]
    with sesion_sistema(motor_app) as s:   # y entran en la siguiente vez que Horma puntúe sola
        assert repo_tareas.ofertas_en_lote(s) == []


def test_con_un_perfil_nuevo_mientras_tanto_las_notas_no_salen_como_del_perfil_nuevo(
        app, motor_app, motor_migrador, con_lote):
    u, ids, cliente = con_lote
    version, huella = _sql(motor_migrador, "select (lote ->> 'version')::int, lote ->> 'huella' from tareas")[0]
    perfil_hecho(motor_app, u)   # una versión nueva del perfil
    cliente.terminado = True
    tarea_lotes.recoger_de_usuarias(motor_app, cliente, proveedor=NoLlama())
    versiones = {v for (v,) in _sql(motor_migrador, "select distinct perfil_version from matches")}
    assert versiones == {version}
    assert {h for (h,) in _sql(motor_migrador, "select distinct huella_perfil from matches")} == {huella}


def test_con_la_baja_pedida_no_se_guarda_nada_y_el_lote_se_cancela_y_se_borra(motor_app, motor_migrador, con_lote):
    u, _, cliente = con_lote
    cuenta.pedir_baja(motor_app, u)
    assert _sql(motor_migrador, "select estado, lote from tareas") == [("error", None)]
    assert _sql(motor_migrador, "select lote_id, cancelar from lotes_por_borrar") == [("lote-1", True)]
    cliente.terminado = True
    tarea_lotes.recoger_de_usuarias(motor_app, cliente, proveedor=NoLlama())
    assert _notas(motor_migrador) == {}
    tarea_lotes.borrar_pendientes(motor_app, cliente)
    assert cliente.cancelados == ["lote-1"] and cliente.borrados == ["lote-1"]
    assert _sql(motor_migrador, "select count(*) from lotes_por_borrar")[0][0] == 0


def test_si_la_baja_llega_mientras_se_recoge_no_se_guarda_nada(motor_app, motor_migrador, con_lote):
    u, _, cliente = con_lote
    _sql(motor_migrador, "update usuarias set baja_pedida_en = now() where id = :u", u=u)   # sin pasar por la función
    cliente.terminado = True
    assert tarea_lotes.recoger_de_usuarias(motor_app, cliente, proveedor=NoLlama())["cerradas"] == 1
    assert _notas(motor_migrador) == {}
    assert _sql(motor_migrador, "select estado, motivo_error, lote from tareas") == [("error", "cuenta cerrada", None)]
    assert _sql(motor_migrador, "select lote_id, cancelar from lotes_por_borrar") == [("lote-1", False)]


def test_el_barrido_cuenta_como_conocido_el_lote_de_una_tarea_en_lote(motor_app, motor_migrador, con_lote):
    _, _, cliente = con_lote
    with sesion_sistema(motor_app) as s:
        assert "lote-1" in repo_lotes.conocidos(s)
    assert tarea_lotes.barrido(motor_app, cliente) == 0   # no lo toma por ajeno
    _sql(motor_migrador, "update tareas set estado = 'hecha', lote = null")
    assert tarea_lotes.barrido(motor_app, cliente) == 1    # ya sin tarea ni anotación: sí
