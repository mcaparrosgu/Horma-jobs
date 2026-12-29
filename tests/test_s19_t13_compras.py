"""Spec 019, T13 (RF-19.14 a 19.17, 19.19): «Tus compras» y desistir, con la cuenta de lo devuelto."""
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from test_f3_t14_t17_api import (
    archivos,  # noqa: F401
    entrar,
)
from test_s19_t10_comprar import (
    ajuste,  # noqa: F401
    app,  # noqa: F401
    compras,
)
from test_s19_t11_confirmar import filas
from test_s19_t12_correo import ANA, con_correo, correos, pagar  # noqa: F401

from horma.web.queue import worker
from horma.web.services import pases

ESTATICOS = Path(__file__).resolve().parent.parent / "horma" / "web" / "static"
NADA = "Has usado todas las candidaturas de esta compra: no hay nada que devolver."

pytestmark = [pytest.mark.bd, pytest.mark.usefixtures("sin_pase_de_prueba")]


def ref_de(app, sesion):  # noqa: F811
    return app.state.stripe.sesiones[sesion]["client_reference_id"]


def usar(motor, usuaria_id, del_pase=0, de_paquete=0, desde=None):
    """Candidaturas ya contadas (017): las del pase, en el periodo de ese pase, y las de paquete."""
    with motor.begin() as m:
        if desde is None:
            desde = m.execute(text("select coalesce((select desde from pases where usuaria_id = :u "
                                   "order by desde limit 1), now())"), {"u": usuaria_id}).scalar_one()
        m.execute(text("insert into consumo (usuaria_id, periodo_desde, del_pase, de_paquete) "
                       "values (:u, :d, :p, :q)"),
                  {"u": usuaria_id, "d": desde, "p": del_pase, "q": de_paquete})


def pagada_hace(motor, ref, dias):
    with motor.begin() as m:
        m.execute(text("update compras set pagada_en = now() - make_interval(days => :d) where ref = :r"),
                  {"d": dias, "r": ref})


def desistir(c, h, ref):
    return c.post(f"/api/compras/{ref}/desistir", headers=h)


def test_sin_compras_no_hay_apartado(app, ajuste):  # noqa: F811
    c, _, _ = entrar(app, "ana")
    assert c.get("/api/compras").json() == []
    assert TestClient(app).get("/api/compras").status_code == 401


def test_tus_compras_lleva_lo_comprado_su_factura_y_el_boton(app, ajuste, motor_migrador):  # noqa: F811
    c, h, _ = entrar(app, "ana")
    s = pagar(app, c, h)
    pagar(app, c, h, "paquete")
    (paquete, pase) = c.get("/api/compras").json()   # la más reciente, primero
    assert (pase["titulo"], pase["precio"], pase["estado"]) == ("Pase de 30 días", "12,99 €", "Pagada")
    assert (paquete["titulo"], paquete["precio"]) == ("5 candidaturas", "3,99 €")
    assert pase["factura_url"] == f"https://factura.stripe.test/in_sim_{ref_de(app, s)}"
    assert pase["ref"] == ref_de(app, s) and pase["fecha"]
    assert pase["desistir_url"] == f"/cuenta/desistir/{pase['ref']}" and pase["sin_devolucion"] is None


def test_no_enseña_las_pendientes_ni_las_de_otra(app, ajuste):  # noqa: F811
    c, h, _ = entrar(app, "ana")
    c.post("/api/compras", json={"producto": "pase", "empezar_ya": True, "sabe_lo_que_pierde": True},
           headers=h)
    assert c.get("/api/compras").json() == []
    s = pagar(app, c, h)
    otra, h2, _ = entrar(app, "bea")
    assert otra.get("/api/compras").json() == []
    ref = ref_de(app, s)
    assert otra.get(f"/api/compras/{ref}/desistir").status_code == 404
    assert desistir(otra, h2, ref).status_code == 404


@pytest.mark.parametrize("dias, hay", [(0, True), (1, True), (14, True), (15, False)])
def test_los_dias_1_a_14_si_y_el_15_no(app, ajuste, motor_migrador, dias, hay):  # noqa: F811
    c, h, _ = entrar(app, "ana")
    ref = ref_de(app, pagar(app, c, h))
    pagada_hace(motor_migrador, ref, dias)
    (compra,) = c.get("/api/compras").json()
    assert bool(compra["desistir_url"]) is hay
    assert c.get(f"/api/compras/{ref}/desistir").status_code == (200 if hay else 409)
    assert desistir(c, h, ref).status_code == (200 if hay else 409)
    assert compras(motor_migrador)[0]["estado"] == ("desistida" if hay else "pagada")


@pytest.mark.parametrize("usadas, devuelve", [(0, "12,99 €"), (1, "12,35 €"), (3, "11,05 €"), (19, "0,65 €"),
                                              (20, None)])
def test_la_cuenta_del_pase(app, ajuste, motor_migrador, usadas, devuelve):  # noqa: F811
    c, h, u = entrar(app, "ana")
    ref = ref_de(app, pagar(app, c, h))
    usar(motor_migrador, u, del_pase=usadas)
    (compra,) = c.get("/api/compras").json()
    if devuelve is None:
        assert (compra["desistir_url"], compra["sin_devolucion"]) == (None, NADA)
        assert c.get(f"/api/compras/{ref}/desistir").status_code == 409
        assert desistir(c, h, ref).status_code == 409
        return
    d = c.get(f"/api/compras/{ref}/desistir").json()
    assert d["devuelve"] == devuelve
    assert d["texto"] == (f"Has usado {usadas} de las 20 candidaturas de este pase. "
                          f"Te devolvemos {devuelve}. Tu pase acaba ahora; todo lo que has hecho sigue aquí.")


def test_el_pase_sin_empezar_devuelve_todo_aunque_gaste_otro(app, ajuste, motor_migrador):  # noqa: F811
    c, h, u = entrar(app, "ana")
    pagar(app, c, h)
    ref = ref_de(app, pagar(app, c, h))   # el segundo va detrás del primero
    usar(motor_migrador, u, del_pase=20)   # el primero, gastado entero
    d = c.get(f"/api/compras/{ref}/desistir").json()
    assert (d["devuelve"], d["texto"]) == (
        "12,99 €", "Has usado 0 de las 20 candidaturas de este pase. Te devolvemos 12,99 €. "
                   "Tu pase se quita; todo lo que has hecho sigue aquí.")


def test_la_cuenta_del_paquete_con_dos_paquetes_gasta_del_mas_antiguo(app, ajuste, motor_migrador):  # noqa: F811
    c, h, u = entrar(app, "ana")
    viejo = ref_de(app, pagar(app, c, h, "paquete"))
    nuevo = ref_de(app, pagar(app, c, h, "paquete"))
    usar(motor_migrador, u, de_paquete=7)   # 5 del viejo y 2 del nuevo
    por_ref = {x["ref"]: x for x in c.get("/api/compras").json()}
    assert (por_ref[viejo]["desistir_url"], por_ref[viejo]["sin_devolucion"]) == (None, NADA)
    assert por_ref[nuevo]["desistir_url"]
    assert c.get(f"/api/compras/{nuevo}/desistir").json()["texto"] == (
        "Has usado 2 de las 5 candidaturas de este paquete. Te devolvemos 2,40 €. "
        "Las 3 que te quedan de este paquete se quitan.")


def test_con_dos_usadas_en_total_el_viejo_devuelve_2_40_y_el_nuevo_todo(app, ajuste, motor_migrador):  # noqa: F811
    c, h, u = entrar(app, "ana")
    viejo = ref_de(app, pagar(app, c, h, "paquete"))
    nuevo = ref_de(app, pagar(app, c, h, "paquete"))
    usar(motor_migrador, u, de_paquete=2)
    assert c.get(f"/api/compras/{viejo}/desistir").json()["devuelve"] == "2,40 €"
    assert c.get(f"/api/compras/{nuevo}/desistir").json()["devuelve"] == "3,99 €"
    assert "Las 5 que te quedan" in c.get(f"/api/compras/{nuevo}/desistir").json()["texto"]


def test_desistir_de_un_pase_lo_acaba_y_adelanta_el_encadenado(
        app, ajuste, correos, motor_app, motor_migrador):  # noqa: F811
    c, h, u = entrar(app, "ana")
    con_correo(motor_app, u)
    primero = ref_de(app, pagar(app, c, h))
    pagar(app, c, h)
    usar(motor_migrador, u, del_pase=3)
    correos.clear()
    r = desistir(c, h, primero)
    assert r.status_code == 200 and "11,05 €" in r.json()["mensaje"]
    uno, dos = filas(motor_migrador, "select * from pases order by id")
    ahora = filas(motor_migrador, "select now() as t")[0]["t"]
    assert uno["hasta"] <= ahora and dos["desde"] <= ahora
    assert (dos["hasta"] - dos["desde"]).days == 30
    (compra, _) = compras(motor_migrador)
    assert (compra["estado"], compra["devuelto_cent"], compra["devolucion"]) == ("desistida", 1105, "hecha")
    assert compra["desistida_en"]
    # la devolución, pedida a Stripe con una clave que impide repetirla
    ((pago, importe),) = app.state.stripe.devoluciones.values()
    assert (pago, importe) == (compra["stripe_pago"], 1105)
    assert len(app.state.stripe.devoluciones) == 1
    # el acuse, con la fecha y la hora, lo desistido y lo que se devuelve
    ((destino, asunto, cuerpo),) = correos
    assert (destino, asunto) == (ANA, "Has desistido de tu compra en Horma: pase de 30 días")
    for parte in ("Fecha y hora del desistimiento:", "Pase de 30 días", "12,99 €", "11,05 €",
                  "hora de Madrid"):
        assert parte in cuerpo, parte
    assert compra["acuse_en"]
    # ya no se puede repetir, ni sale otro acuse
    assert desistir(c, h, primero).status_code == 409
    assert len(correos) == 1 and len(app.state.stripe.devoluciones) == 1
    (en_lista, _) = c.get("/api/compras").json()[::-1]
    assert en_lista["estado"] == "Desistida · devueltos 11,05 €" and en_lista["desistir_url"] is None


def test_desistir_de_un_paquete_deja_solo_las_usadas(app, ajuste, motor_migrador):  # noqa: F811
    c, h, u = entrar(app, "ana")
    ref = ref_de(app, pagar(app, c, h, "paquete"))
    usar(motor_migrador, u, de_paquete=2)
    assert desistir(c, h, ref).status_code == 200
    (paquete,) = filas(motor_migrador, "select * from paquetes")
    assert paquete["candidaturas"] == 2 and paquete["desistido_en"]
    (compra,) = compras(motor_migrador)
    assert (compra["devuelto_cent"], compra["estado"]) == (240, "desistida")


def test_el_saldo_de_paquete_sigue_siendo_una_resta(app, ajuste, motor_app, motor_migrador):  # noqa: F811
    c, h, u = entrar(app, "ana")
    ref = ref_de(app, pagar(app, c, h, "paquete"))
    pagar(app, c, h, "paquete")
    usar(motor_migrador, u, de_paquete=2)
    desistir(c, h, ref)   # el primero se queda en 2; el segundo sigue con 5
    with motor_app.begin() as m:
        m.execute(text("select set_config('app.usuaria_id', :u, true)"), {"u": str(u)})
        assert m.execute(text("select saldo_paquete(:u)"), {"u": u}).scalar_one() == 5


def test_si_stripe_falla_queda_desistida_y_la_devolucion_pendiente(app, ajuste, motor_migrador):  # noqa: F811
    c, h, u = entrar(app, "ana")
    ref = ref_de(app, pagar(app, c, h))
    app.state.stripe.caido = True
    assert desistir(c, h, ref).status_code == 200
    (compra,) = compras(motor_migrador)
    assert (compra["estado"], compra["devolucion"], compra["devuelto_cent"]) == (
        "desistida", "pendiente", 1299)
    assert app.state.stripe.devoluciones == {}
    (en_lista,) = c.get("/api/compras").json()
    assert en_lista["estado"] == "Desistida · te devolvemos 12,99 €"


def test_sin_csrf_no_desiste_y_con_el_cobro_apagado_sigue_pudiendo(app, ajuste, motor_migrador):  # noqa: F811
    c, h, _ = entrar(app, "ana")
    ref = ref_de(app, pagar(app, c, h))
    assert c.post(f"/api/compras/{ref}/desistir").status_code == 403
    ajuste(HORMA_COBRO_MODO="apagado")   # lo ya pagado se puede desistir aunque el cobro se apague
    assert len(c.get("/api/compras").json()) == 1
    assert desistir(c, h, ref).status_code == 200


def test_los_codigos_de_pase_no_son_compras(app, ajuste, motor_app, motor_migrador):  # noqa: F811
    c, h, u = entrar(app, "ana")
    codigo = pases.crear(motor_app, 1, None)
    assert c.post("/api/pase/codigo", json={"codigo": codigo}, headers=h).status_code == 200
    assert filas(motor_migrador, "select 1 from pases where origen = 'codigo'")
    assert c.get("/api/compras").json() == []


def test_el_acuse_que_no_salio_se_reintenta_una_sola_vez(app, ajuste, correos, motor_app, motor_migrador):  # noqa: F811
    c, h, u = entrar(app, "ana")
    con_correo(motor_app, u)
    ref = ref_de(app, pagar(app, c, h))
    correos.clear()
    correos.caida = True
    desistir(c, h, ref)
    assert correos == [] and compras(motor_migrador)[0]["acuse_en"] is None
    correos.caida = False
    for _ in range(2):
        worker.comprobar("cobro", motor_app, None, 0.0)
    assert [x[1] for x in correos] == ["Has desistido de tu compra en Horma: pase de 30 días"]


def test_las_paginas_de_desistir(app, ajuste):  # noqa: F811
    c, h, _ = entrar(app, "ana")
    ref = ref_de(app, pagar(app, c, h))
    r = c.get(f"/cuenta/desistir/{ref}")
    assert r.status_code == 200 and "Confirmar desistimiento" in r.text
    r = TestClient(app).get(f"/cuenta/desistir/{ref}", follow_redirects=False)
    assert (r.status_code, r.headers["location"]) == (302, "/")
    assert c.get("/cuenta/desistir/no-es-una-ref").status_code == 422
    js = (ESTATICOS / "desistir.js").read_text(encoding="utf-8")
    assert "/desistir" in js and "Confirmar desistimiento" not in js   # el texto vive en la página


def test_tus_compras_va_tras_la_cuenta_y_antes_de_privacidad():
    html = (ESTATICOS / "configuracion.html").read_text(encoding="utf-8")
    assert html.index('id="t-horma"') < html.index('id="t-compras"') < html.index('id="t-privacidad"')
    js = (ESTATICOS / "configuracion.js").read_text(encoding="utf-8")
    assert "Desistir del contrato aquí" in js and "Ver la factura" in js
