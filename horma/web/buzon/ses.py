"""Amazon SES en Irlanda (D-180): SES deja cada correo en S3 y las copias salen por SES. Los clientes se
pasan desde fuera: las pruebas usan dobles, sin cuenta ni red."""
from email.message import EmailMessage

from horma.config import Ajustes


class Ses:
    def __init__(self, s3, ses, cubo: str):
        self.s3, self.ses, self.cubo = s3, ses, cubo

    @classmethod
    def de_ajustes(cls, a: Ajustes) -> "Ses":
        import boto3

        sesion = boto3.session.Session(region_name=a.aws_region,
                                       aws_access_key_id=a.aws_access_key_id or None,
                                       aws_secret_access_key=a.aws_secret_access_key or None)
        return cls(sesion.client("s3"), sesion.client("sesv2"), a.horma_s3_correo)

    def claves(self) -> list[str]:
        salida: list[str] = []
        pagina: dict = {}
        while True:
            r = self.s3.list_objects_v2(Bucket=self.cubo, **pagina)
            salida += [o["Key"] for o in r.get("Contents", [])]
            if not r.get("IsTruncated"):
                return salida
            pagina = {"ContinuationToken": r["NextContinuationToken"]}

    def leer(self, clave: str) -> bytes:
        return self.s3.get_object(Bucket=self.cubo, Key=clave)["Body"].read()

    def copiar(self, mensaje: bytes, destino: str) -> None:
        self.ses.send_email(Destination={"ToAddresses": [destino]}, Content={"Raw": {"Data": mensaje}})

    def enviar(self, remitente: str, destino: str, asunto: str, cuerpo: str,
               adjuntos: tuple[tuple[str, bytes], ...] = ()) -> None:
        """Un correo de Horma a la usuaria (la víspera, la confirmación de compra con su PDF)."""
        m = EmailMessage()
        m["From"], m["To"], m["Subject"] = remitente, destino, asunto
        m.set_content(cuerpo)
        for nombre, pdf in adjuntos:
            m.add_attachment(pdf, maintype="application", subtype="pdf", filename=nombre)
        self.copiar(m.as_bytes(), destino)
