"""017, T07 (RF-17.26): alerta `tope_usuarias`, una al día y sin identificadores. Base real. La de gasto del
día la cubre `test_f4_t22_alertas`."""
# ruff: noqa: E501, F811 - nombres largos y SQL en línea
import pytest
from sqlalchemy import text

from horma.config import ajustes
from horma.web import alertas

pytestmark = pytest.mark.bd


def _sql(motor, sentencia, **datos):
    with motor.begin() as c:
        r = c.execute(text(sentencia), datos)
        return r.all() if r.returns_rows else None


def _usuaria_que_gasta(motor, sub, usd):
    u = _sql(motor, "insert into usuarias (google_sub) values (:s) returning id", s=sub)[0][0]
    _sql(motor, "insert into tareas (usuaria_id, tipo, entidad_id, tope_coste, coste_acumulado, estado) "
                "values (:u, 'perfilar', 1, 10, :c, 'hecha')", u=u, c=usd)
    return u


def _comprobar(motor_app):
    a = ajustes().model_copy(update={"smtp_host": "", "alerta_gasto_dia_usd": 5.0})
    return [(x["tipo"], x["valor"], x["umbral"]) for x in alertas.comprobar(motor_app, a)]


def test_sin_ninguna_en_su_tope_no_sale(motor_app, motor_migrador, bd_limpia):
    _usuaria_que_gasta(motor_migrador, "ana", 0.5)
    assert _comprobar(motor_app) == []


def test_una_al_dia_con_el_recuento_y_sin_identificadores(motor_app, motor_migrador, bd_limpia, caplog):
    _usuaria_que_gasta(motor_migrador, "ana-secreta", 2.0)
    _usuaria_que_gasta(motor_migrador, "eva-secreta", 2.0)
    assert _comprobar(motor_app) == [("tope_usuarias", 2, 0)]
    assert _comprobar(motor_app) == []
    assert "Hoy 2 usuarias han llegado a su tope del día." in caplog.text and "secreta" not in caplog.text
    assert _sql(motor_migrador, "select tipo, detalle from alertas") == [("tope_usuarias", "")]


@pytest.mark.parametrize("dia, periodo, texto", [
    (1, 0, "Hoy 1 usuaria ha llegado a su tope del día."),
    (0, 2, "Hoy 2 usuarias han llegado a su tope del periodo."),
    (2, 1, "Hoy 2 usuarias han llegado a su tope del día. Al del periodo, 1.")])
def test_el_texto(dia, periodo, texto):
    assert alertas._formato("tope_usuarias", dia, periodo)[1] == texto
