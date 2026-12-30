"""Spec 011, T50: reconocer una alerta de empleo por código (RF-11.36). Sin base, red ni modelo."""
from email import message_from_bytes, policy

from horma.tools.alertas import LECTORES
from horma.tools.alertas.reconocer import reconocer
from horma.web.buzon.base import leer_correo


def ses(dominio: str, dmarc: str = "pass") -> str:
    """Lo que SES antepone al correo que recibe."""
    return (f"amazonses.com; spf=pass smtp.mailfrom={dominio}; dkim=pass header.i=@{dominio}; "
            f"dmarc={dmarc} header.from={dominio};")


def test_una_alerta_con_dmarc_pass_se_reconoce_por_portal():
    assert reconocer("alerta@jobalert.indeed.com", ses("jobalert.indeed.com")) == "indeed"
    assert reconocer("avisos@infojobs.net", ses("infojobs.net")) == "infojobs"
    assert reconocer("jobalerts-noreply@linkedin.com", ses("linkedin.com")) == "linkedin"


def test_falsificada_o_sin_veredicto_no_se_reconoce():
    assert reconocer("alerta@indeed.com", ses("indeed.com", "fail")) is None
    assert reconocer("alerta@indeed.com", ses("indeed.com", "none")) is None
    assert reconocer("alerta@indeed.com", "") is None
    assert reconocer("alerta@indeed.com", "amazonses.com; spf=pass; dkim=pass;") is None


def test_un_dominio_parecido_no_pasa():
    for falso in ("indeed.com.ejemplo.net", "notindeed.com", "indeed.com.", "ejemplo.net"):
        assert reconocer(f"alerta@{falso}", ses(falso)) is None
    assert reconocer("alerta@indeed.com", ses("otro.example")) is None   # el DMARC es de otro dominio


def test_solo_vale_el_veredicto_de_ses_no_uno_que_traiga_el_remitente():
    assert reconocer("alerta@indeed.com", "otro.servidor; dmarc=pass header.from=indeed.com;") is None


def test_un_portal_sin_lector_activo_no_se_reconoce():
    sin_linkedin = {k: v for k, v in LECTORES.items() if k != "linkedin"}
    assert reconocer("a@linkedin.com", ses("linkedin.com"), activos=sin_linkedin) is None
    assert reconocer("a@indeed.com", ses("indeed.com"), activos=sin_linkedin) == "indeed"


def test_el_correo_lleva_el_primer_veredicto_y_no_otro_que_el_remitente_ponga_detras():
    crudo = (f"Authentication-Results: {ses('indeed.com', 'fail')}\r\n"
             f"Authentication-Results: {ses('indeed.com')}\r\n"
             "From: alerta@indeed.com\r\nTo: x@hormajobs.com\r\nSubject: s\r\n\r\ncuerpo\r\n").encode()
    c = leer_correo(crudo)
    assert "dmarc=fail" in c.autenticacion
    assert reconocer(c.remitente, c.autenticacion) is None
    assert message_from_bytes(crudo, policy=policy.default)["From"] == "alerta@indeed.com"
