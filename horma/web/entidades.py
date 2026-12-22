"""Nombres de entidades que ella pide que salgan en su CV (spec 015, RF-15.48 a 15.50).

Van cifrados junto a su contacto (`usuarias.contacto`, clave `entidades`: número → cifrado) y fuera del
perfil, que solo lleva «una entidad social (N)». El nombre se pone solo al componer un PDF. Un número borrado
queda a nulo y no se reutiliza."""
import io
import json

from cryptography.fernet import InvalidToken
from pypdf import PdfReader
from sqlalchemy import text
from sqlalchemy.orm import Session

from horma.tools.datos_delicados import NUMERADA, sin_numeros
from horma.web import cifrado

# Las copias de lo enviado que llevan un nombre van cifradas: un PDF empieza por «%PDF» y lo cifrado, no.
__all__ = ["sin_numeros"]
_CIFRADAS = "{col} is not null and substring({col} from 1 for 4) <> '%PDF'::bytea"


def guardados(s: Session) -> dict[str, str | None]:
    """Número → nombre cifrado (o nulo, si se quitó)."""
    return s.execute(text("select contacto->'entidades' from usuarias")).scalar_one_or_none() or {}


def nombres(s: Session) -> dict[str, str]:
    """Los nombres vigentes, legibles. Sin clave maestra o con otra, ninguno: sale el texto neutro."""
    salida = {}
    for n, valor in guardados(s).items():
        if valor:
            try:
                salida[n] = cifrado.descifrar(valor.encode())
            except (cifrado.SinClave, InvalidToken):
                continue
    return salida


def _escribir(s: Session, usuaria_id: int, datos: dict) -> None:
    s.execute(text("update usuarias set contacto = coalesce(contacto, '{}'::jsonb) "
                   "|| jsonb_build_object('entidades', cast(:e as jsonb)) where id = :u"),
              {"e": json.dumps(datos), "u": usuaria_id})


def siguiente(s: Session) -> int:
    return max((int(n) for n in guardados(s)), default=0) + 1


def guardar(s: Session, usuaria_id: int, numero: str, nombre: str) -> None:
    """Cifra antes de escribir: sin clave maestra lanza `SinClave` y no queda nada."""
    _escribir(s, usuaria_id, {**guardados(s), numero: cifrado.cifrar(nombre).decode()})


def quitar(s: Session, usuaria_id: int, numeros: set[str] | None = None) -> None:
    """Borra esos nombres (o todos) y las copias de PDF cifradas que los lleven (RF-15.50)."""
    datos = guardados(s)
    fuera = {n for n in datos if datos[n] and (numeros is None or n in numeros)}
    if not fuera:
        return
    legibles = [v for n, v in nombres(s).items() if n in fuera]
    _borrar_copias(s, fuera, None if numeros is None else legibles)
    _escribir(s, usuaria_id, {n: None if n in fuera else v for n, v in datos.items()})


def _borrar_copias(s: Session, fuera: set[str], con: list[str] | None) -> None:
    """Las copias de esos números: por el texto de su candidatura, que los lleva aunque el nombre haya
    cambiado desde que se envió, y por el nombre que dicen. Con `con` a nulo, todas."""
    for tipo in ("cv", "carta"):
        col = f"{tipo}_pdf"
        filas = s.execute(text(
            f"select e.id, e.{col}, c.{tipo}_contenido from envios e join candidaturas c "
            f"on c.id = e.candidatura_id where {_CIFRADAS.format(col='e.' + col)}")).all()
        for fila_id, contenido, escrito in filas:
            if con is None or fuera & numeros_en(escrito) or _lleva(bytes(contenido), con):
                s.execute(text(f"update envios set {col} = null where id = :i"), {"i": fila_id})


def _lleva(copia: bytes, buscados: list[str]) -> bool:
    """Si la copia dice alguno de esos nombres; si no se puede abrir, se cuenta que sí."""
    try:
        paginas = PdfReader(io.BytesIO(abrir(copia))).pages
        dicho = " ".join(" ".join(p.extract_text() for p in paginas).split()).casefold()
    except Exception:  # noqa: BLE001 - ante la duda, se borra
        return True
    return any(" ".join(n.split()).casefold() in dicho for n in buscados)


def con_nombres(s: Session, contenido: str) -> str:
    """El texto como saldrá en el PDF: cada «una entidad social (N)» con su nombre, o sin el número."""
    if not contenido or not NUMERADA.search(contenido):
        return contenido
    vigentes = nombres(s)
    return NUMERADA.sub(lambda m: vigentes.get(m[2], m[1]), contenido)


def lleva_nombre(s: Session, *textos: str | None) -> bool:
    vigentes = nombres(s)
    return any(m[2] in vigentes for t in textos if t for m in NUMERADA.finditer(t))


def numeros_en(datos) -> set[str]:
    return {m[2] for m in NUMERADA.finditer(json.dumps(datos, ensure_ascii=False))}


def proteger(pdf: bytes | None, con_nombre: bool) -> bytes | None:
    """La copia de lo que sale (RF-11.13): cifrada si lleva un nombre."""
    if pdf is None or not con_nombre:
        return pdf
    return cifrado.cifrar_bytes(pdf)


def abrir(copia: bytes | None) -> bytes | None:
    if copia is None:
        return None
    copia = bytes(copia)
    return cifrado.descifrar_bytes(copia) if copia.startswith(b"gAAAA") else copia   # así empieza Fernet
