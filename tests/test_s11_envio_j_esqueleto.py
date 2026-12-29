"""Spec 011, bloque J, T59: el esqueleto de un formulario y la grabación de una sola vez (RF-11.37 a 11.37c).
Páginas inventadas; sin red, sin navegador y sin disco."""
import builtins
import json
import re

import pytest

from horma.tools import esqueleto_formulario as ef

# Una página inventada con todo lo que NO debe salir: textos, el nombre y la foto de una persona, un correo,
# enlaces, valores, claves ocultas y números de identificación.
PAGINA = """
<html><head><title>Ingeniera de datos en Acme Ficticia</title></head><body>
<h1>Trabaja con María Pérez en Acme Ficticia</h1>
<img src="https://cdn.ejemplo.test/personas/maria-perez.jpg" alt="María Pérez, tu responsable">
<a href="mailto:maria.perez@acme-ficticia.test">Escríbele a María</a>
<a href="https://acme-ficticia.test/privacidad?token=SECRETO-ENLACE">Política de privacidad</a>
<form action="/candidaturas/8421/enviar" method="POST" enctype="multipart/form-data">
  <input type="hidden" name="authenticity_token" value="CLAVE-OCULTA-123">
  <input type="hidden" name="session_key" value="SESION-999">
  <fieldset>
    <legend>Tus datos de Acme</legend>
    <label for="n">Nombre de pila</label>
    <input id="n" name="candidate[first_name]" type="text" required value="Lucía"
           placeholder="Tu nombre, Lucía">
    <input name="candidate[email]" type="email" required value="lucia@correo.test">
    <input name="candidate[phone]" type="tel">
  </fieldset>
  <fieldset>
    <legend>Documentos</legend>
    <input name="candidate[resume]" type="file" required
           accept=".pdf, .DOC, application/pdf, javascript:alert(1)">
    <input name="candidate[cover_letter]" type="file" accept=".pdf" multiple>
  </fieldset>
  <input name="answers[question_55012]" type="text" aria-required="true">
  <textarea name="answers[question_55013]">Escribe aquí tu historia con Acme</textarea>
  <select name="answers[question_55014]"><option value="">Elige</option><option value="a">Madrid</option>
    <option value="b">Lima</option><option value="c">Quito</option></select>
  <input type="radio" name="answers[question_55015]" value="si">
  <input type="radio" name="answers[question_55015]" value="no">
  <input type="checkbox" name="candidate[consent]" required>
  <div class="g-recaptcha" data-sitekey="SITEKEY-123"></div>
  <button type="submit">Enviar a Acme</button>
</form></body></html>
"""


@pytest.fixture
def esq():
    return ef.esqueleto(PAGINA)


def _campos(e):
    return [c for f in e["formularios"] for c in f["campos"]]


def test_solo_saca_lo_permitido(esq):
    texto = json.dumps(esq, ensure_ascii=False)
    for prohibido in ("María", "Pérez", "Acme", "Lucía", "lucia@", "maria.perez", "http", "SECRETO",
                      "CLAVE-OCULTA", "SESION-999", "SITEKEY", "8421", "55012", "55013", "Nombre de pila",
                      "Elige", "Madrid", "Lima", "Escribe aquí", "javascript", "authenticity_token",
                      "session_key", "cdn."):
        assert prohibido not in texto, prohibido


def test_nombre_tipo_orden_obligatorio_y_opciones(esq):
    c = {x["nombre"]: x for x in _campos(esq)}
    assert [x["orden"] for x in _campos(esq)] == list(range(len(_campos(esq))))
    nombre = c["candidate[first_name]"]
    assert (nombre["tipo"], nombre["obligatorio"]) == ("text", True)
    assert c["candidate[email]"]["tipo"] == "email" and c["candidate[phone]"]["obligatorio"] is False
    assert c["candidate[consent]"]["tipo"] == "checkbox" and c["candidate[consent]"]["obligatorio"] is True
    inventados = [x for n, x in c.items() if n.startswith("answers[question_")]
    assert [(x["tipo"], x["opciones"], x["obligatorio"]) for x in inventados] == [
        ("text", 0, True), ("textarea", 0, False), ("select", 3, False), ("radio", 2, False)]


def test_los_identificadores_numericos_se_cambian_por_otros_inventados(esq):
    numeros = [n for x in _campos(esq) for n in re.findall(r"\d+", x["nombre"])]
    assert len(numeros) == 4 and not set(numeros) & {"55012", "55013", "55014", "55015"}
    nombres = [x["nombre"] for x in _campos(esq) if x["nombre"].startswith("answers[")]
    assert len(set(nombres)) == 4   # preguntas distintas siguen siendo distintas


def test_los_ocultos_no_son_campos(esq):
    assert not any(x["tipo"] == "hidden" for x in _campos(esq))
    assert {x["nombre"] for x in _campos(esq)}.isdisjoint({"authenticity_token", "session_key"})


def test_como_se_agrupan_y_se_suben_los_archivos(esq):
    [formulario] = esq["formularios"]
    assert (formulario["metodo"], formulario["enctype"]) == ("post", "multipart/form-data")
    archivos = {x["nombre"]: x for x in formulario["campos"] if x["tipo"] == "file"}
    assert archivos["candidate[resume]"]["formatos"] == [".pdf", ".doc", "application/pdf"]
    assert archivos["candidate[resume]"]["multiple"] is False and archivos["candidate[resume]"]["obligatorio"]
    assert archivos["candidate[cover_letter]"]["multiple"] is True
    grupos = {x["nombre"]: x["grupo"] for x in formulario["campos"]}
    assert grupos["candidate[first_name]"] == grupos["candidate[phone]"] != grupos["candidate[resume]"]
    assert grupos["candidate[resume]"] == grupos["candidate[cover_letter]"]


def test_detecta_el_captcha_y_la_cuenta(esq):
    assert esq["captcha"] is True and esq["cuenta"] is False
    otra = ef.esqueleto('<form><input type="email" name="a"><input type="password" name="p"></form>')
    assert otra["cuenta"] is True and otra["captcha"] is False
    marco = '<iframe src="https://www.google.com/recaptcha/api2/anchor"></iframe>'
    assert ef.esqueleto(marco)["captcha"] is True


# --- Cuándo parar (RF-11.37b) ---
LIBRE = "User-agent: *\nAllow: /\n"
SIN_CAPTCHA = ef.esqueleto('<form method="post"><input name="candidate[email]" type="email"></form>')


def test_para_si_robots_veta_la_pagina():
    veta = "User-agent: *\nDisallow: /jobs\n"
    assert "robots" in ef.motivo_parada(veta, "https://x.test/jobs/1", SIN_CAPTCHA)
    assert "robots" in ef.motivo_parada(None, "https://x.test/jobs/1", SIN_CAPTCHA)   # no se pudo leer
    assert ef.motivo_parada(LIBRE, "https://x.test/jobs/1", SIN_CAPTCHA) is None


def test_para_con_captcha_cuenta_o_sin_formulario(esq):
    assert "captcha" in ef.motivo_parada(LIBRE, "https://x.test/j", esq)
    cuenta = ef.esqueleto('<form><input type="password" name="p"></form>')
    assert "cuenta" in ef.motivo_parada(LIBRE, "https://x.test/j", cuenta)
    assert "formulario" in ef.motivo_parada(LIBRE, "https://x.test/j", ef.esqueleto("<p>Solo texto</p>"))


def test_solo_pasan_las_peticiones_de_lectura():
    assert ef.peticion_permitida("GET") and ef.peticion_permitida("get")
    for metodo in ("POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"):
        assert not ef.peticion_permitida(metodo)


# --- La grabación, de una sola vez ---
class Abre:
    def __init__(self, html=PAGINA, error=None):
        self.llamadas, self.html, self.error = [], html, error

    def __call__(self, url):
        self.llamadas.append(url)
        if self.error:
            raise self.error
        return self.html


def test_con_robots_que_veta_no_abre_la_pagina():
    abre = Abre()
    r = ef.grabar("https://x.test/jobs/1", lambda u: "User-agent: *\nDisallow: /\n", abre)
    assert "robots" in r["parada"] and "esqueleto" not in r and abre.llamadas == []


def test_con_captcha_para_y_no_reintenta(monkeypatch):
    abre = Abre()
    r = ef.grabar("https://x.test/jobs/1", lambda u: LIBRE, abre)
    assert "captcha" in r["parada"] and "esqueleto" not in r and len(abre.llamadas) == 1


def test_con_error_para_sin_reintentar_y_solo_dice_el_tipo():
    abre = Abre(error=TimeoutError("Acme Ficticia tardó; token=SECRETO"))
    r = ef.grabar("https://x.test/jobs/1", lambda u: LIBRE, abre)
    assert r == {"parada": "error: TimeoutError"} and len(abre.llamadas) == 1
    r = ef.grabar("https://x.test/jobs/1", lambda u: (_ for _ in ()).throw(OSError("secreto")), Abre())
    assert r == {"parada": "error: OSError"}


def test_sin_captcha_devuelve_solo_el_esqueleto_y_no_escribe_en_disco(monkeypatch, tmp_path):
    def prohibido(*a, **k):
        raise AssertionError("no se escribe nada en disco")

    monkeypatch.setattr(builtins, "open", prohibido)
    monkeypatch.chdir(tmp_path)
    limpia = PAGINA.replace('<div class="g-recaptcha" data-sitekey="SITEKEY-123"></div>', "")
    r = ef.grabar("https://x.test/jobs/1", lambda u: LIBRE, Abre(limpia))
    assert set(r) == {"esqueleto"} and "SECRETO" not in json.dumps(r) and list(tmp_path.iterdir()) == []


# --- La segunda visita (D-453): el formulario de cookies no cuenta y solo se pulsa «Apply» ---
COOKIES = """
<form action="/cookies" method="get">
  <input type="checkbox" name="cookies[analytics]"><input type="checkbox" name="cookies[marketing]">
  <input type="checkbox" name="cookies[necessary]" checked disabled>
  <button type="submit">Save preferences</button>
</form>
"""


def test_el_formulario_de_cookies_no_es_un_formulario_de_candidatura():
    solo = ef.esqueleto(COOKIES)
    assert solo["formularios"] == []
    con_otro = ef.esqueleto(COOKIES + PAGINA)
    assert len(con_otro["formularios"]) == 1
    assert [c["nombre"] for c in con_otro["formularios"][0]["campos"]][0] == "candidate[first_name]"


def test_con_solo_el_formulario_de_cookies_para_sin_inventar_un_esqueleto():
    r = ef.grabar("https://x.test/jobs/1", lambda u: LIBRE, Abre(COOKIES))
    assert "formulario" in r["parada"] and "esqueleto" not in r


def test_solo_se_pulsa_apply():
    assert ef.primer_apply(["Home", "Accept all cookies", "Apply", "Apply now"]) == 2
    assert ef.primer_apply(["Jobs", "  Apply for this job ", "Apply"]) == 1
    assert ef.primer_apply(["APPLY"]) == 0


def test_no_se_pulsa_nada_que_se_parezca_a_apply_pero_no_lo_sea():
    assert ef.primer_apply([]) is None
    assert ef.primer_apply(["Save preferences", "Accept cookies", "Reject all", "Sign in", "Share"]) is None
    assert ef.primer_apply(["Apply cookie preferences", "Apply consent", "Applying", "Reapply"]) is None
    assert ef.primer_apply(["Solicitar", "Aplicar", "Postular"]) is None   # solo «Apply» (D-453)


def test_tras_pulsar_solo_se_sigue_en_teamtailor():
    assert ef.es_de_teamtailor("https://career.teamtailor.com/jobs/1/apply")
    assert ef.es_de_teamtailor("https://acme.teamtailor.com/jobs/1")
    assert not ef.es_de_teamtailor("https://teamtailor.com.falsa.test/jobs/1")
    assert not ef.es_de_teamtailor("https://otro.test/apply")
    assert not ef.es_de_teamtailor("")
