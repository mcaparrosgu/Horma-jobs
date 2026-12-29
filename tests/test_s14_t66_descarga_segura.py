"""Spec 014, T66 (RF-14.46): la descarga de una dirección que pega el usuario. Sin red y sin base de datos."""
import time

import httpx
import pytest

from horma.tools import descargar

PUBLICA = "151.101.1.1"


def _publica(_host):
    return [PUBLICA]


def _pedir(url, responder, **kw):
    kw.setdefault("resolver", _publica)
    kw.setdefault("plazo", time.monotonic() + 20)
    return descargar.pedir_seguro(url, transporte=httpx.MockTransport(responder), **kw)


def test_conecta_a_la_ip_validada_con_su_nombre():
    vistas = []

    def responder(req):
        vistas.append(req)
        return httpx.Response(200, text="hola")

    pagina = _pedir("https://empresa.com/oferta/1234", responder)

    (req,) = vistas
    assert req.url.host == PUBLICA
    assert req.headers["host"] == "empresa.com"
    assert req.extensions["sni_hostname"] == "empresa.com"
    assert req.headers["user-agent"] == "HormaBot/0.1 (robot@hormajobs.com)"
    assert (pagina.estado, pagina.texto, pagina.url) == (200, "hola", "https://empresa.com/oferta/1234")


def test_resuelve_una_vez_por_salto_y_usa_esa_ip():
    """Un DNS que cambia entre la comprobación y la conexión no se usa (rebinding)."""
    respuestas = iter([[PUBLICA], ["127.0.0.1"]])
    vistas = []

    def responder(req):
        vistas.append(req.url.host)
        return httpx.Response(200, text="hola")

    _pedir("https://empresa.com/x", responder, resolver=lambda _h: next(respuestas))

    assert vistas == [PUBLICA]


def test_prefiere_ipv4():
    vistas = []

    def responder(req):
        vistas.append(req.url.host)
        return httpx.Response(200, text="hola")

    _pedir("https://empresa.com/x", responder, resolver=lambda _h: ["2a00:1450:4003:80a::200e", PUBLICA])

    assert vistas == [PUBLICA]


def test_una_web_solo_ipv6_se_pide_a_su_ip():
    vistas = []

    def responder(req):
        vistas.append(req)
        return httpx.Response(200, text="hola")

    _pedir("https://empresa.com:8443/x", responder, resolver=lambda _h: ["2a00:1450:4003:80a::200e"])

    (req,) = vistas
    assert req.url.host == "2a00:1450:4003:80a::200e" and req.url.port == 8443
    assert req.headers["host"] == "empresa.com:8443"


@pytest.mark.parametrize("destino", [
    "http://empresa.com/x", "https://127.0.0.1/x", "https://localhost/x", "https://www.linkedin.com/jobs/1"])
def test_no_sigue_una_redireccion_que_no_pasa_la_validacion(destino):
    vistas = []

    def responder(req):
        vistas.append(req)
        return httpx.Response(302, headers={"location": destino})

    with pytest.raises(descargar.Prohibida):
        _pedir("https://empresa.com/x", responder)
    assert len(vistas) == 1


def test_no_sigue_una_redireccion_a_un_nombre_que_resuelve_a_una_ip_privada():
    def responder(req):
        return httpx.Response(302, headers={"location": "https://interno.empresa.com/x"})

    with pytest.raises(descargar.Prohibida):
        _pedir("https://empresa.com/x", responder,
               resolver=lambda h: ["10.0.0.5"] if h.startswith("interno") else [PUBLICA])


def test_cinco_saltos_como_mucho_y_sin_cookies():
    vistas = []

    def responder(req):
        vistas.append(req)
        return httpx.Response(302, headers={"location": f"/x{len(vistas)}", "set-cookie": "s=1; Path=/"})

    with pytest.raises(descargar.Prohibida):
        _pedir("https://empresa.com/x", responder)
    assert len(vistas) == 5
    assert all("cookie" not in r.headers for r in vistas)


def test_corta_una_respuesta_demasiado_grande():
    def responder(req):
        return httpx.Response(200, content=iter([b"a" * 600, b"a" * 600]))

    with pytest.raises(descargar.DemasiadoGrande):
        _pedir("https://empresa.com/x", responder, max_bytes=1000)


def test_rechaza_una_respuesta_comprimida_dos_veces():
    """Cada compresión multiplica el tamaño: dos o más pueden llenar la memoria con muy poco."""
    def responder(req):
        return httpx.Response(200, headers={"content-encoding": "gzip, gzip"}, content=iter([b"x"]))

    with pytest.raises(descargar.DemasiadoGrande):
        _pedir("https://empresa.com/x", responder)


def test_no_pide_nada_fuera_de_plazo():
    with pytest.raises(descargar.FueraDePlazo):
        _pedir("https://empresa.com/x", lambda req: pytest.fail("no debía pedir"),
               plazo=time.monotonic() - 1)


def test_corta_una_respuesta_que_no_acaba_a_tiempo():
    def lenta():
        yield b"a"
        time.sleep(0.2)
        yield b"b"

    with pytest.raises(descargar.FueraDePlazo):
        _pedir("https://empresa.com/x", lambda req: httpx.Response(200, content=lenta()),
               plazo=time.monotonic() + 0.1)


def test_pregunta_antes_de_cada_salto_si_se_puede_pedir():
    vistas = []

    def responder(req):
        vistas.append(req)
        return httpx.Response(302, headers={"location": "https://otra.com/x"})

    with pytest.raises(descargar.Prohibida):
        _pedir("https://empresa.com/x", responder, permitida=lambda u: "otra.com" not in u)
    assert len(vistas) == 1
