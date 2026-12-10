"""Spec 011, bloque H, T41, T42 y T44: la tanda, parar y la vigilancia, con el reloj simulado."""
from datetime import UTC, datetime

import pytest
from sqlalchemy import text
from test_f3_t14_t17_api import _candidatura, _oferta, _perfil, archivos, entrar  # noqa: F401
from test_s11_envio_b_api import _activar, _con_correo, app  # noqa: F401
from test_s11_envio_d_pasos import _fila, sin_red, variante  # noqa: F401

from horma.llm.simulado import ProveedorSimulado
from horma.web.db import sesion_de, sesion_sistema
from horma.web.services import aplicar, portales, tanda

pytestmark = pytest.mark.bd


def en(dia: int, hora: int, minuto: int = 0) -> datetime:
    """Diciembre de 2026 en Madrid (UTC+1): el 11 es viernes y el 14, lunes."""
    return datetime(2026, 12, dia, hora - 1, minuto, tzinfo=UTC)


def _en_cola(app_, motor, cuantos=1, sub="ana", **ajustes):
    """Ana con `cuantos` envíos pedidos por ella y ya preparados."""
    c, h, u = entrar(app_, sub)
    _con_correo(motor, u)
    _perfil(motor, u)
    assert _activar(c, h, **ajustes).status_code == 204
    envios = []
    for n in range(cuantos):
        cid = _candidatura(motor, u, _oferta(motor, f"Camarera {n}"))
        assert c.post(f"/api/envio/candidaturas/{cid}", headers=h).status_code == 204
        with sesion_de(motor, u) as s:
            consulta = text("select id from envios where candidatura_id = :c")
            envio = s.execute(consulta, {"c": cid}).scalar_one()
        aplicar.preparar(motor, u, envio, ProveedorSimulado([]))
        envios.append(envio)
    return c, h, u, envios


def _pasada(motor, ahora):
    """Lo que hace el worker cada minuto."""
    tanda.ciclo(motor, ahora)
    aplicar.avanzar(motor, ahora)


def _estados(motor, u, envios):
    return [_fila(motor, u, e)["estado"] for e in envios]


def test_sale_a_su_hora_y_solo_en_sus_dias(app, motor_app, variante):  # noqa: F811
    _, _, u, envios = _en_cola(app, motor_app)
    _pasada(motor_app, en(12, 9))   # sábado
    _pasada(motor_app, en(14, 8, 29))
    assert _estados(motor_app, u, envios) == ["en_tanda"]
    _pasada(motor_app, en(14, 8, 30))
    assert _estados(motor_app, u, envios) == ["enviada"]


def test_encendido_tarde_hay_una_sola_tanda_y_lo_nuevo_espera(app, motor_app, variante):  # noqa: F811
    c, h, u, primeros = _en_cola(app, motor_app)
    _pasada(motor_app, en(11, 19))
    assert _estados(motor_app, u, primeros) == ["enviada"]
    cid = _candidatura(motor_app, u, _oferta(motor_app, "Otra"))
    c.post(f"/api/envio/candidaturas/{cid}", headers=h)
    with sesion_de(motor_app, u) as s:
        nuevo = s.execute(text("select max(id) from envios")).scalar_one()
    aplicar.preparar(motor_app, u, nuevo, ProveedorSimulado([]))
    _pasada(motor_app, en(11, 20))
    assert _estados(motor_app, u, [nuevo]) == ["en_tanda"]


def test_nunca_pasa_del_tope(app, motor_app, variante):  # noqa: F811
    _, _, u, envios = _en_cola(app, motor_app, cuantos=3, tope_diario=2)
    _pasada(motor_app, en(14, 9))
    assert _estados(motor_app, u, envios) == ["enviada", "enviada", "en_tanda"]


def test_parar_todo_en_mitad_de_la_tanda_corta_el_siguiente(app, motor_app, variante, monkeypatch):  # noqa: F811
    c, h, u, envios = _en_cola(app, motor_app, cuantos=3)
    real = aplicar.enviar

    def enviar_y_parar(engine, usuaria_id, envio_id):
        salida = real(engine, usuaria_id, envio_id)
        c.post("/api/envio/parar", headers=h)
        return salida

    monkeypatch.setattr(aplicar, "enviar", enviar_y_parar)
    _pasada(motor_app, en(14, 9))
    assert _estados(motor_app, u, envios) == ["enviada", "cancelada", "cancelada"]


def test_el_apagado_general_gana_a_todo(app, motor_app, variante):  # noqa: F811
    _, _, u, envios = _en_cola(app, motor_app)
    portales.apagar(motor_app, True)
    _pasada(motor_app, en(14, 9))
    assert _estados(motor_app, u, envios) == ["en_tanda"]
    portales.apagar(motor_app, False)
    _pasada(motor_app, en(14, 10))
    assert _estados(motor_app, u, envios) == ["enviada"]


def test_la_vispera_prepara_por_la_regla_avisa_y_al_dia_siguiente_sale(app, motor_app, variante,  # noqa: F811
                                                                       monkeypatch):
    c, h, u = entrar(app, "ana")
    _con_correo(motor_app, u)
    _perfil(motor_app, u)
    assert _activar(c, h).status_code == 204
    oferta = _oferta(motor_app)
    monkeypatch.setattr(tanda.servicio_envios, "que_entraria",
                        lambda e, usuaria: [{"id": oferta, "empresa": "Bar Luna", "nota": 90}])
    correos = []
    monkeypatch.setattr(tanda.correo_usuaria, "enviar", lambda *a: correos.append(a))

    tanda.ciclo(motor_app, en(13, 15))   # domingo por la tarde
    tanda.ciclo(motor_app, en(13, 16))   # repetirlo no prepara otra
    with sesion_de(motor_app, u) as s:
        filas = s.execute(text("select id, origen, estado, candidatura_id from envios")).all()
    assert [(f.origen, f.estado) for f in filas] == [("regla", "preparando")]
    with sesion_de(motor_app, u) as s:   # como la deja el worker al terminar
        s.execute(text("update candidaturas set preparacion = 'lista', cv_contenido = 'CV de Lucía' "
                       "where id = :i"), {"i": filas[0].candidatura_id})
    monkeypatch.setattr(aplicar, "cumple_regla", lambda *a: True)
    aplicar.preparar(motor_app, u, filas[0].id, ProveedorSimulado([]))

    tanda.ciclo(motor_app, en(13, 18))
    tanda.ciclo(motor_app, en(13, 19))
    assert len(correos) == 1
    destino, asunto, cuerpo = correos[0]
    assert destino == "lucia@ejemplo.test" and "Mañana a las 08:30" in asunto and "Bar Luna" in cuerpo
    _pasada(motor_app, en(14, 9))
    assert _estados(motor_app, u, [filas[0].id]) == ["enviada"]


def test_lo_de_la_regla_sin_avisar_no_sale(app, motor_app, variante):  # noqa: F811
    _, _, u, envios = _en_cola(app, motor_app)
    with sesion_de(motor_app, u) as s:
        s.execute(text("update envios set origen = 'regla'"))
    _pasada(motor_app, en(14, 9))
    assert _estados(motor_app, u, envios) == ["en_tanda"]


def test_parar_una_pregunta_el_porque_y_propone_pausar(app, motor_app, variante):  # noqa: F811
    c, h, u, envios = _en_cola(app, motor_app, cuantos=5, tope_diario=10)
    with sesion_de(motor_app, u) as s:
        s.execute(text("update envios set origen = 'regla'"))
    assert c.post(f"/api/envio/parar/{envios[0]}", json={}, headers=h).status_code == 422
    for n, envio in enumerate(envios):
        r = c.post(f"/api/envio/parar/{envio}", json={"porque": "empresa"}, headers=h)
        assert r.status_code == 200 and r.json()["proponer_pausa"] is (n == 4)
    assert c.post(f"/api/envio/parar/{envios[0]}", json={"porque": "otro"}, headers=h).status_code == 404
    assert _fila(motor_app, u, envios[0])["parado_porque"] == "empresa"


def _portal(motor):
    with sesion_sistema(motor) as s:
        return dict(s.execute(text("select * from portales_envio where portal = 'mentira'")).mappings().one())


def test_un_formulario_que_cambia_pausa_el_portal(app, motor_app, variante, monkeypatch):  # noqa: F811
    _, _, u, envios = _en_cola(app, motor_app, cuantos=2)
    with sesion_de(motor_app, u) as s:
        s.execute(text("update envios set portal = 'otro' where id = :i"), {"i": envios[1]})
    monkeypatch.setitem(portales.FORMA["mentira"], "apellidos", "texto")
    portales.vigilar(motor_app, en(14, 7))
    assert _portal(motor_app)["en_pausa"] and "apellidos" in _portal(motor_app)["ultimo_fallo"]
    assert _estados(motor_app, u, envios) == ["enviala_tu", "en_tanda"]   # el resto sigue
    with sesion_sistema(motor_app) as s:
        assert s.execute(text("select tipo from alertas")).scalars().all() == ["envio_pausa"]
    assert portales.reactivar(motor_app, "mentira")
    assert not _portal(motor_app)["en_pausa"] and _portal(motor_app)["comprobado_en"] is None


def test_dos_fallos_seguidos_pausan_y_un_acierto_los_borra(motor_app, bd_limpia):
    portales.resultado(motor_app, "mentira", bien=False)
    portales.resultado(motor_app, "mentira", bien=True)
    portales.resultado(motor_app, "mentira", bien=False)
    assert not _portal(motor_app)["en_pausa"]
    portales.resultado(motor_app, "mentira", bien=False)
    assert _portal(motor_app)["en_pausa"]


def test_admin_envios_solo_para_administradoras(app):  # noqa: F811
    c, h, _ = entrar(app, "ana")
    assert c.get("/api/admin/envios/estado").status_code == 403
    assert c.put("/api/admin/envios/apagado", json={"apagado": True}, headers=h).status_code == 403
