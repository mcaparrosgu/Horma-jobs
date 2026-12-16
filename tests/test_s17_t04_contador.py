"""017, T04 (RF-17.7, 17.9 y 17.10): el contador de candidaturas del pase y del paquete. Base real."""
import pytest
from sqlalchemy import text

# ruff: noqa: E501, F811 - nombres largos, SQL en línea y fixtures importadas
from horma.web.db import sesion_de
from horma.web.queue import worker
from horma.web.services import presupuesto

pytestmark = pytest.mark.bd

PREPARADA = {"cv_base_id": None, "cv_base_motivo": "", "cv_contenido": "CV", "cv_traza": [],
             "carta_contenido": "Carta", "carta_traza": [], "huecos": [], "avisos": [], "cobertura_ats": None,
             "redacciones_cv": 1, "redacciones_carta": 1, "problemas_juez": [], "instrucciones_embebidas": [],
             "perfil_version": 1}


def _sql(motor, sentencia, **datos):
    with motor.begin() as c:
        r = c.execute(text(sentencia), datos)
        return r.all() if r.returns_rows else None


def _usuaria(motor, sub="ana"):
    return _sql(motor, "insert into usuarias (google_sub) values (:s) returning id", s=sub)[0][0]


def _candidatura(motor, u):
    oferta = _sql(motor, "insert into ofertas (usuaria_id, texto_crudo) values (:u, 'x') returning id", u=u)[0][0]
    return _sql(motor, "insert into candidaturas (usuaria_id, oferta_id) values (:u, :o) returning id",
                u=u, o=oferta)[0][0]


def _preparar(motor_app, u, c, preparacion="lista"):
    with sesion_de(motor_app, u) as s:
        worker.MANEJADORES["candidatura"].guardar(s, {"usuaria_id": u, "entidad_id": c},
                                                  {**PREPARADA, "preparacion": preparacion})


def _consumo(motor):
    return [tuple(f) for f in _sql(motor, "select del_pase, de_paquete from consumo order by periodo_desde")]


def _margen(motor_app, u, candidatura=None):
    with sesion_de(motor_app, u) as s:
        return presupuesto.margen(s, u, "candidatura", candidatura_id=candidatura)


def test_cuenta_al_quedar_lista_o_pendiente_y_no_al_rehacer_ni_con_error(motor_app, motor_migrador, bd_limpia):
    ana = _usuaria(motor_migrador)
    una, otra, fallida = (_candidatura(motor_migrador, ana) for _ in range(3))
    _preparar(motor_app, ana, una)
    _preparar(motor_app, ana, otra, "pendiente_de_ti")
    with sesion_de(motor_app, ana) as s:
        worker.MANEJADORES["candidatura"].marcar_error(s, {"usuaria_id": ana, "entidad_id": fallida}, "roto")
    _preparar(motor_app, ana, una)  # «Volver a preparar»
    assert _consumo(motor_migrador) == [(2, 0)]
    assert _sql(motor_migrador, "select contada_de, contada_en is null from candidaturas order by id") == [
        ("pase", False), ("pase", False), (None, True)]


def test_borrar_una_contada_no_devuelve_nada(motor_app, motor_migrador, bd_limpia):
    ana = _usuaria(motor_migrador)
    _preparar(motor_app, ana, _candidatura(motor_migrador, ana))
    _sql(motor_migrador, "delete from candidaturas")
    assert _consumo(motor_migrador) == [(1, 0)]


def test_con_una_sola_libre_la_que_se_esta_preparando_ya_la_ocupa(motor_app, motor_migrador, bd_limpia):
    ana = _usuaria(motor_migrador)
    _sql(motor_migrador, "update planes set candidaturas_periodo = 1 where clave = 'pase'")
    primera = _candidatura(motor_migrador, ana)  # en_curso
    segunda = _candidatura(motor_migrador, ana)
    assert _margen(motor_app, ana, segunda).motivo == "cupo"
    _preparar(motor_app, ana, segunda, "pendiente_de_ti")
    assert _margen(motor_app, ana, primera).motivo == "cupo"
    assert _margen(motor_app, ana, segunda).motivo is None  # ya contó: rehacerla no pide cupo
    with pytest.raises(presupuesto.SinPresupuesto) as e, sesion_de(motor_app, ana) as s:
        presupuesto.encolar(s, ana, "candidatura", primera, 1.0, 3)
    assert str(e.value) == "Has usado las 1 candidaturas de tu pase. Todo lo que has hecho sigue aquí."


def test_las_del_paquete_van_despues_y_su_saldo_pasa_al_periodo_siguiente(motor_app, motor_migrador, bd_limpia):
    ana = _usuaria(motor_migrador)
    _sql(motor_migrador, "update planes set candidaturas_periodo = 1 where clave = 'pase'")
    _sql(motor_migrador, "insert into paquetes (usuaria_id, candidaturas, origen) values (:u, 5, 'compra')", u=ana)
    for _ in range(3):
        _preparar(motor_app, ana, _candidatura(motor_migrador, ana))
    assert _consumo(motor_migrador) == [(1, 2)]
    _sql(motor_migrador, "update pases set hasta = now() - interval '1 second'")
    with sesion_de(motor_app, ana) as s:
        assert s.execute(text("select saldo_paquete(:u)"), {"u": ana}).scalar_one() == 3
    assert _margen(motor_app, ana).motivo is None  # sin pase, con las 3 que le quedan
