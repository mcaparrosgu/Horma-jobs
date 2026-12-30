"""Spec 011, bloque J, T61: el adaptador de Teamtailor (RF-11.39). Sin Postgres, red ni navegador."""
import pytest

from horma import config
from horma.schemas.contacto import Contacto
from horma.schemas.envio import PORTAL, Respuesta
from horma.tools.leer_formulario import leer_formulario
from horma.tools.responder_formulario import Datos, responder
from horma.web.canales.base import FalloDeRed
from horma.web.canales.mentira import CanalDeMentira
from horma.web.portal_prueba import teamtailor
from horma.web.services import portales

CARTA = "candidate[job_applications_attributes][101][cover_letter]"
TURNOS = "candidate[answers_attributes][103][choices][]"
FINDE = "candidate[answers_attributes][101][boolean]"
# Los nombres internos del formulario, con los textos en otro idioma.
EN_SUECO = f"""<form method="post">
<label for="a">Förnamn</label><input id="a" name="candidate[first_name]" type="text">
<label for="b">Efternamn</label><input id="b" name="candidate[last_name]" type="text">
<label for="c">E-post</label><input id="c" name="candidate[email]" type="email">
<label for="d">Telefon</label><input id="d" name="candidate[phone]" type="tel">
<input type="file" id="candidate_resume_remote_url">
<input type="text" name="candidate[resume_remote_url]" hidden>
<input type="file" id="candidate_file_remote_url" multiple>
<textarea name="{CARTA}"></textarea>
<label><input type="checkbox" name="candidate[consent_given]" value="1"> Jag samtycker</label>
</form>"""


@pytest.fixture(autouse=True)
def prueba(monkeypatch):
    monkeypatch.setenv("HORMA_ENVIO_MODO", "prueba")
    config.ajustes.cache_clear()
    yield
    config.ajustes.cache_clear()


def _leer(variante="normal"):
    return leer_formulario(teamtailor.pagina(variante), "teamtailor")


def _datos(nombre="Lucía Ramos"):
    return Datos(contacto=Contacto(nombre=nombre, telefono="+34 600 000 000", ciudad="Madrid"),
                 direccion="lucia@correo.test",
                 documentos={"cv": "cv.pdf", "carta": "carta.pdf", "carta_texto": "Hola, equipo."})


def _por_campo(resultado):
    return {r.campo: r for r in resultado.respuestas}


def test_un_boton_de_opcion_y_un_grupo_de_casillas_se_leen_con_sus_opciones():
    campos = {c.id: c for c in _leer().campos}
    finde = campos[FINDE]
    assert (finde.tipo, finde.opciones) == ("seleccion", ["Sí", "No"])
    assert finde.etiqueta == "¿Puedes trabajar los fines de semana?"
    assert campos[TURNOS].tipo == "seleccion" and len(campos[TURNOS].opciones) == 6
    assert campos[TURNOS].opciones[1] == "Tarde"


def test_solo_salen_los_campos_de_la_candidatura_y_en_su_orden():
    ids = [c.id for c in _leer().campos]
    assert ids[:4] == [FINDE, "candidate[answers_attributes][102][boolean]", TURNOS,
                       "candidate[answers_attributes][104][text]"]
    assert "candidate[resume_remote_url]" not in ids and "candidate[file_remote_url]" not in ids
    assert not [i for i in ids if i.startswith("iti-")] and len(ids) == 15
    formulario = _leer()
    assert formulario.portal == "teamtailor" and not formulario.captcha and not formulario.sin_soporte
    assert _leer("captcha").captcha


def test_los_campos_fijos_se_rellenan_por_su_nombre_interno_y_no_por_el_texto():
    formulario = leer_formulario(EN_SUECO, "teamtailor")
    hecho = responder(formulario, _datos())
    valores = {c: r.valor for c, r in _por_campo(hecho).items()}
    assert valores == {"candidate[first_name]": "Lucía", "candidate[last_name]": "Ramos",
                       "candidate[email]": "lucia@correo.test", "candidate[phone]": "+34 600 000 000",
                       "candidate_resume_remote_url": "cv.pdf", "candidate_file_remote_url": "carta.pdf",
                       CARTA: "Hola, equipo."}
    # Un consentimiento que no se entiende como acuse de privacidad no se marca: decide ella (RF-11.8).
    assert [(p.campo, p.motivo) for p in hecho.pausas] == [("candidate[consent_given]", "consentimiento")]


def test_en_la_copia_marca_el_acuse_y_deja_los_voluntarios_sin_marcar():
    hecho = responder(_leer(), _datos())
    valores = _por_campo(hecho)
    assert valores["candidate[consent_given]"].valor == "marcada"
    assert valores["candidate[consent_given]"].enlace == "/_portal-prueba/politica"
    assert valores["candidate[consent_given_future_jobs]"].valor is None
    assert valores["candidate[consent_given_sms]"].valor is None
    assert valores["candidate[location][query]"].valor == "Madrid"
    assert not hecho.pausas
    assert {c.id for c in hecho.pendientes} == {
        FINDE, TURNOS, "candidate[answers_attributes][104][text]"}   # el permiso lo resuelve el código


def test_con_dos_apellidos_pregunta_en_vez_de_partir_el_nombre():
    hecho = responder(_leer(), _datos("Lucía Ramos Ortiz"))
    assert {p.campo for p in hecho.pausas} == {"candidate[first_name]", "candidate[last_name]"}


def test_un_tipo_desconocido_obligatorio_es_enviala_tu_y_voluntario_queda_en_blanco():
    base = '<form method="post"><input type="{}" name="candidate[rareza]"{}></form>'
    obligatorio = leer_formulario(base.format("color", " required"), "teamtailor")
    voluntario = leer_formulario(base.format("color", ""), "teamtailor")
    cuenta = leer_formulario(base.format("password", ""), "teamtailor")
    assert obligatorio.sin_soporte and cuenta.sin_soporte
    assert not voluntario.sin_soporte and voluntario.campos == []


def test_las_variantes_paran_como_en_el_portal_de_mentira():
    motivos = {v: [p.motivo for p in responder(_leer(v), _datos()).pausas]
               for v in ("consentimiento", "declaracion")}
    assert motivos == {"consentimiento": ["consentimiento"], "declaracion": ["declaracion"]}
    assert [p.motivo for p in responder(_leer("dato"), _datos()).pausas] == ["dato"]
    assert "candidate[answers_attributes][105][text]" in {
        c.id for c in responder(_leer("pregunta"), _datos()).pendientes}


def test_el_canal_sin_red_lee_y_envia_a_la_copia():
    canal, pulsado = CanalDeMentira(), []
    formulario = canal.leer_formulario(PORTAL + "teamtailor/normal")
    assert formulario.portal == "teamtailor"
    recibo = canal.enviar(PORTAL + "teamtailor/normal", formulario,
                          [Respuesta(campo="candidate[first_name]", valor="Lucía")], {"cv": b"%PDF"},
                          al_pulsar=lambda: pulsado.append(True))
    captura = canal.confirmar(recibo)
    assert pulsado == [True] and b"Copia de prueba" in captura and "Lucía".encode() not in captura
    with pytest.raises(FalloDeRed):
        canal.leer_formulario(PORTAL + "teamtailor/fallo_antes")
    with pytest.raises(FalloDeRed):
        canal.enviar(PORTAL + "teamtailor/fallo_despues", formulario, [], {}, al_pulsar=lambda: None)


def test_la_vigilancia_mira_los_dos_portales(monkeypatch):
    assert set(portales.VIGILADOS) == {"mentira", "teamtailor"}
    assert portales.problema("teamtailor") is None and portales.problema("mentira") is None
    original = teamtailor.pagina
    monkeypatch.setattr(teamtailor, "pagina",
                        lambda v: original(v).replace("candidate[email]", "candidate[correo]"))
    assert portales.problema("teamtailor") == "el formulario ha cambiado: candidate[email]"
    assert portales.problema("mentira") is None
