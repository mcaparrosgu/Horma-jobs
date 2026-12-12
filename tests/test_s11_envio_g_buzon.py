"""Spec 011, bloque G, T35: el buzón local y SES, la copia, su límite y la firma de SNS. Con dobles: sin
cuenta de AWS ni red."""
import base64
import io
import json
from datetime import UTC, datetime, timedelta
from email import message_from_bytes, policy

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.x509.oid import NameOID
from fastapi.testclient import TestClient

from horma import config
from horma.web import correo_usuaria
from horma.web.buzon import sns
from horma.web.buzon.base import componer_copia, leer_correo
from horma.web.buzon.ses import Ses
from horma.web.routers import correo as ruta

TEMA = "arn:aws:sns:eu-west-1:000000000000:correo"
CERT = "https://sns.eu-west-1.amazonaws.com/inventado.pem"


def eml(de="Bar Luna <rrhh@barluna.test>", para="ana.prueba.abcd@hormajobs.com", asunto="Tu candidatura",
        cuerpo="Hola, hemos recibido tu candidatura.", extra=""):
    return (f"From: {de}\r\nTo: {para}\r\nSubject: {asunto}\r\nReturn-Path: <x@y.test>\r\n"
            f"DKIM-Signature: v=1; d=barluna.test\r\nMessage-ID: <1@barluna.test>\r\n{extra}"
            f"MIME-Version: 1.0\r\nContent-Type: text/plain; charset=utf-8\r\n\r\n{cuerpo}\r\n").encode()


def test_la_copia_sale_del_dominio_y_se_responde_a_quien_escribio():
    copia = message_from_bytes(componer_copia(eml(), "ana@hormajobs.com", "lucia@ejemplo.test"),
                               policy=policy.default)
    assert copia["From"].addresses[0].addr_spec == "ana@hormajobs.com"
    assert copia["From"].addresses[0].display_name == "Bar Luna (vía Horma)"
    assert (str(copia["To"]), str(copia["Reply-To"])) == ("lucia@ejemplo.test", "rrhh@barluna.test")
    assert copia["DKIM-Signature"] is None and copia["Return-Path"] is None and copia["Message-ID"] is None
    assert str(copia["Subject"]) == "Tu candidatura" and "hemos recibido" in copia.get_content()


def test_el_destinatario_oculto_sale_de_la_cabecera_que_anade_ses():
    crudo = eml(para="lista@otra.test", extra="Received: by inbound for ana.x@hormajobs.com; now\r\n")
    assert "ana.x@hormajobs.com" in leer_correo(crudo).destinatarios


class S3Doble:
    def __init__(self, objetos):
        self.objetos = objetos

    def list_objects_v2(self, Bucket, ContinuationToken=None):  # noqa: N803
        claves = sorted(self.objetos)
        i = int(ContinuationToken or 0)
        r = {"Contents": [{"Key": claves[i]}], "IsTruncated": i + 1 < len(claves)}
        return r | ({"NextContinuationToken": str(i + 1)} if r["IsTruncated"] else {})

    def get_object(self, Bucket, Key):  # noqa: N803
        return {"Body": io.BytesIO(self.objetos[Key])}


class SesDoble:
    def __init__(self):
        self.enviados = []

    def send_email(self, **k):
        self.enviados.append(k)


def test_ses_lee_de_s3_por_paginas_y_copia_por_ses():
    salida = SesDoble()
    buzon = Ses(S3Doble({"a": b"1", "b": b"2"}), salida, "cubo")
    assert buzon.claves() == ["a", "b"] and buzon.leer("b") == b"2"
    buzon.copiar(b"crudo", "lucia@ejemplo.test")
    assert salida.enviados == [{"Destination": {"ToAddresses": ["lucia@ejemplo.test"]},
                                "Content": {"Raw": {"Data": b"crudo"}}}]


@pytest.fixture
def ajuste(monkeypatch):
    def poner(**variables):
        for k, v in variables.items():
            monkeypatch.setenv(k, v)
        config.ajustes.cache_clear()
    poner(HORMA_ENVIO_MODO="prueba", HORMA_CORREOS_PRUEBA="lucia@ejemplo.test")
    yield poner
    config.ajustes.cache_clear()


def test_con_ses_el_aviso_de_la_vispera_sale_del_dominio(ajuste, monkeypatch):
    salida = SesDoble()
    monkeypatch.setattr(Ses, "de_ajustes", classmethod(lambda cls, a: cls(None, salida, "cubo")))
    ajuste(HORMA_BUZON="ses", SMTP_HOST="")
    assert correo_usuaria.enviar("lucia@ejemplo.test", "Mañana", "Cuerpo")
    mensaje = message_from_bytes(salida.enviados[0]["Content"]["Raw"]["Data"], policy=policy.default)
    assert mensaje["From"].addresses[0].addr_spec == "avisos@hormajobs.com"
    assert not correo_usuaria.enviar("otra@ejemplo.test", "Mañana", "Cuerpo")   # RT-20


# --- Firma de SNS y ruta web -------------------------------------------------------------------------------
@pytest.fixture(scope="module")
def firmante():
    clave = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    nombre = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "sns.amazonaws.com")])
    ahora = datetime.now(UTC)
    cert = (x509.CertificateBuilder().subject_name(nombre).issuer_name(nombre).public_key(clave.public_key())
            .serial_number(1).not_valid_before(ahora - timedelta(days=1))
            .not_valid_after(ahora + timedelta(days=1)).sign(clave, hashes.SHA256()))
    pem = cert.public_bytes(serialization.Encoding.PEM)

    def firmar(mensaje, tema=TEMA, **cambios):
        aviso = {"Type": "Notification", "MessageId": "1", "TopicArn": tema, "Message": json.dumps(mensaje),
                 "Timestamp": "2026-12-12T10:00:00Z", "SignatureVersion": "2", "SigningCertURL": CERT}
        aviso |= cambios
        firma = clave.sign(sns.texto_firmado(aviso), padding.PKCS1v15(), hashes.SHA256())
        return aviso | {"Signature": base64.b64encode(firma).decode()}

    return firmar, pem


def test_firma_de_sns(firmante):
    firmar, pem = firmante
    aviso = firmar({"a": 1})
    assert sns.firma_valida(aviso, lambda u: pem)
    assert not sns.firma_valida(aviso | {"Message": "otra cosa"}, lambda u: pem)
    ajeno = firmar({}, SigningCertURL="https://sns.eu-west-1.amazonaws.com.evil.test/x.pem")
    assert not sns.firma_valida(ajeno, lambda u: pem)


def test_la_ruta_rechaza_firmas_falsas_y_temas_ajenos(firmante, ajuste, monkeypatch):
    from fastapi import FastAPI

    firmar, pem = firmante
    monkeypatch.setattr(ruta, "_certificado", lambda u: pem)
    rebotes = []
    monkeypatch.setattr(ruta.servicio, "rebote", lambda e: rebotes.append(e))
    app = FastAPI()
    app.state.engine = None
    app.include_router(ruta.router)
    c = TestClient(app)
    mensaje = {"notificationType": "Bounce"}
    ajuste(HORMA_BUZON="", HORMA_SNS_TEMA="")
    assert c.post(ruta.RUTA, content=json.dumps(firmar(mensaje))).status_code == 404
    ajuste(HORMA_BUZON="ses", HORMA_SNS_TEMA=TEMA)
    falsa = firmar(mensaje) | {"Signature": base64.b64encode(b"no").decode()}
    assert c.post(ruta.RUTA, content=json.dumps(falsa)).status_code == 403
    assert c.post(ruta.RUTA, content=json.dumps(firmar(mensaje, tema=TEMA + "x"))).status_code == 403
    assert c.post(ruta.RUTA, content="no es json").status_code == 400
    assert rebotes == []
    assert c.post(ruta.RUTA, content=json.dumps(firmar(mensaje))).status_code == 204
    assert len(rebotes) == 1
