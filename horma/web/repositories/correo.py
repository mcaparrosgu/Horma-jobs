"""SQL del buzón (spec 011, bloque G). Con la sesión de la usuaria, la RLS limita a lo suyo."""
import json
from datetime import datetime

from sqlalchemy import text
from sqlalchemy.orm import Session

from horma.tools.emparejar_correo import Enviado


def de_quien(s: Session, parte: str) -> dict | None:
    fila = s.execute(text("select usuaria_id, de_baja from usuaria_de_direccion(:p)"),
                     {"p": parte}).mappings().first()
    return dict(fila) if fila else None


def tratado(s: Session, clave: str) -> bool:
    """El correo entero (todos sus destinatarios) ya se trató. Sesión del sistema."""
    return s.execute(text("select 1 from correos_vistos where clave = :c and usuaria_id is null"),
                     {"c": clave}).first() is not None


def dar_por_tratado(s: Session, clave: str, cuando: datetime) -> None:
    s.execute(text("insert into correos_vistos (clave, visto_en, hecho_en) values (:c, :h, :h) "
                   "on conflict do nothing"), {"c": clave, "h": cuando})


def reclamar(s: Session, clave: str, usuaria_id: int, cuando: datetime) -> bool:
    """`False` si ya está hecho o lo trata otro proceso (a los 10 minutos se da por caído)."""
    return s.execute(text(
        "insert into correos_vistos (clave, usuaria_id, visto_en) values (:c, :u, :h) "
        "on conflict (clave) do update set visto_en = excluded.visto_en "
        "where correos_vistos.hecho_en is null "
        "and correos_vistos.visto_en < excluded.visto_en - interval '10 minutes' "
        "returning 1"), {"c": clave, "u": usuaria_id, "h": cuando}).first() is not None


def soltar(s: Session, clave: str) -> None:
    s.execute(text("delete from correos_vistos where clave = :c and hecho_en is null"), {"c": clave})


def cerrar(s: Session, clave: str, cuando: datetime, copiado: bool) -> None:
    s.execute(text("update correos_vistos set hecho_en = :h, copiado_en = :x where clave = :c"),
              {"c": clave, "h": cuando, "x": cuando if copiado else None})


def copias_en_la_ultima_hora(s: Session, cuando: datetime) -> int:
    return s.execute(text("select count(*) from correos_vistos "
                          "where copiado_en > cast(:h as timestamptz) - interval '1 hour'"),
                     {"h": cuando}).scalar_one()


def enviados(s: Session) -> list[Enviado]:
    return [Enviado(f["id"], f["empresa"], f["titulo"]) for f in s.execute(text(
        "select e.id, o.empresa, o.titulo from envios e join candidaturas c on c.id = e.candidatura_id "
        "join ofertas o on o.id = c.oferta_id "
        "where e.estado in ('enviando', 'enviada', 'sin_confirmar') order by e.id desc")).mappings()]


def candidatura_del_envio(s: Session, envio_id: int) -> tuple[int, str]:
    f = s.execute(text("select c.id, c.estado from envios e join candidaturas c on c.id = e.candidatura_id "
                       "where e.id = :i"), {"i": envio_id}).one()
    return f[0], f[1]


def guardar(s: Session, usuaria_id: int, envio_id: int, *, remitente: str, asunto: str, cuerpo: str,
            cuando: datetime) -> int:
    consulta = text("insert into correos_entrantes (usuaria_id, envio_id, remitente, asunto, cuerpo, "
                    "recibido_en) values (:u, :e, :r, :a, :c, :h) returning id")
    valores = {"u": usuaria_id, "e": envio_id, "r": remitente, "a": asunto, "c": cuerpo, "h": cuando}
    return s.execute(consulta, valores).scalar_one()


# --- Bloque G2: seguir las respuestas ------------------------------------------------------------
def entrante(s: Session, correo_id: int) -> dict | None:
    """El correo con su envío y su candidatura, bloqueados mientras se cambian."""
    fila = s.execute(text(
        "select x.etiqueta, x.asunto, x.cuerpo, x.cambio, x.deshecho_en, x.envio_id, e.modo, "
        "e.estado as envio_estado, c.id as candidatura_id, c.estado as candidatura_estado, c.motivo_cierre "
        "from correos_entrantes x join envios e on e.id = x.envio_id "
        "join candidaturas c on c.id = e.candidatura_id where x.id = :i for update of x, e, c"),
        {"i": correo_id}).mappings().first()
    return dict(fila) if fila else None


def etiquetar(s: Session, correo_id: int, etiqueta: str, cambio: dict) -> None:
    s.execute(text("update correos_entrantes set etiqueta = :e, cambio = cast(:c as jsonb) where id = :i"),
              {"i": correo_id, "e": etiqueta, "c": json.dumps(cambio) if cambio else None})


def deshacer(s: Session, correo_id: int, cuando: datetime) -> None:
    s.execute(text("update correos_entrantes set deshecho_en = :h where id = :i"),
              {"i": correo_id, "h": cuando})


def contestado(s: Session, correo_id: int, cuando: datetime) -> None:
    s.execute(text("update correos_entrantes set contestado_en = coalesce(contestado_en, :h) where id = :i"),
              {"i": correo_id, "h": cuando})


def sin_confirmar(s: Session, antes: datetime) -> list[dict]:
    """Sesión del sistema: de quién es cada envío que lleva demasiado sin confirmación."""
    consulta = text("select * from envios_sin_confirmar(:a)")
    return [dict(f) for f in s.execute(consulta, {"a": antes}).mappings()]


def marcar_avisado(s: Session, envio_id: int, cuando: datetime) -> dict | None:
    """`None` si ya se avisó o ya no está sin confirmar: el aviso sale una vez."""
    fila = s.execute(text(
        "update envios e set aviso_confirmacion_en = :h "
        "from candidaturas c join ofertas o on o.id = c.oferta_id "
        "where e.id = :i and c.id = e.candidatura_id and e.estado = 'sin_confirmar' "
        "and e.aviso_confirmacion_en is null returning e.modo, o.titulo, o.empresa, o.url"),
        {"i": envio_id, "h": cuando}).mappings().first()
    return dict(fila) if fila else None
