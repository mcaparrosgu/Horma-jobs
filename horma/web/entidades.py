"""Nombres de entidades que ella pide que salgan en su CV (spec 015, RF-15.48 a 15.50).

Van cifrados junto a su contacto (`usuarias.contacto`, clave `entidades`: número → cifrado) y fuera del
perfil, que solo lleva «una entidad social (N)». El nombre se pone solo al componer un PDF. Un número borrado
queda a nulo y no se reutiliza."""
import io
import json
import logging
import re

from cryptography.fernet import InvalidToken
from pypdf import PdfReader
from sqlalchemy import text
from sqlalchemy.orm import Session

from horma.tools.datos_delicados import NUMERADA, sin_numeros
from horma.web import cifrado

# Las copias de lo enviado que llevan un nombre van cifradas: un PDF empieza por «%PDF» y lo cifrado, no.
__all__ = ["sin_numeros"]
log = logging.getLogger(__name__)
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


def quitar(s: Session, usuaria_id: int, numeros: set[str] | None = None, siguen=None) -> int:
    """Borra esos nombres (o todos) y las copias de PDF cifradas que los lleven (RF-15.50). `siguen`: los
    datos del perfil que se quedan. Devuelve cuántas copias no se han podido abrir y siguen guardadas."""
    datos = guardados(s)
    fuera = {n for n in datos if datos[n] and (numeros is None or n in numeros)}
    if not fuera:
        return 0
    por_nombre = None
    if numeros is not None:   # por nombre, solo el que no lleva ningún otro dato que siga
        legibles = nombres(s)
        otros = [*(v for n, v in legibles.items() if n not in fuera), *_textos(siguen)]
        por_nombre = [v for n, v in legibles.items() if n in fuera and not any(_dice(v, o) for o in otros)]
    sin_abrir = _borrar_copias(s, fuera, por_nombre)
    _escribir(s, usuaria_id, {n: None if n in fuera else v for n, v in datos.items()})
    return sin_abrir


def _textos(datos):
    if isinstance(datos, str):
        yield datos
    elif isinstance(datos, dict | list):
        for x in datos.values() if isinstance(datos, dict) else datos:
            yield from _textos(x)


def _dice(nombre: str, texto: str) -> bool:
    """Si el texto lleva ese nombre, entero y como palabra completa."""
    buscado, dicho = (" ".join(x.split()).casefold() for x in (nombre, texto))
    return re.search(rf"(?<!\w){re.escape(buscado)}(?!\w)", dicho) is not None


def _borrar_copias(s: Session, fuera: set[str], con: list[str] | None) -> int:
    """Las copias de esos números: por el texto de su candidatura, que los lleva aunque el nombre haya
    cambiado desde que se envió, y por los nombres de `con`. Con `con` a nulo, todas. La que no se puede
    abrir para mirarla se queda; devuelve cuántas."""
    sin_abrir = 0
    for tipo in ("cv", "carta"):
        col = f"{tipo}_pdf"
        filas = s.execute(text(
            f"select e.id, e.{col}, c.{tipo}_contenido from envios e join candidaturas c "
            f"on c.id = e.candidatura_id where {_CIFRADAS.format(col='e.' + col)}")).all()
        for fila_id, contenido, escrito in filas:
            if con is not None and not fuera & numeros_en(escrito):
                lleva = _lleva(bytes(contenido), con)
                if lleva is None:
                    sin_abrir += 1
                    log.warning("Una copia enviada (%s) no se ha podido abrir: se queda, cifrada", col)
                if not lleva:
                    continue
            s.execute(text(f"update envios set {col} = null where id = :i"), {"i": fila_id})
    return sin_abrir


def _lleva(copia: bytes, buscados: list[str]) -> bool | None:
    """Si la copia dice alguno de esos nombres; nulo si no se puede abrir."""
    try:
        paginas = PdfReader(io.BytesIO(abrir(copia))).pages
        dicho = " ".join(p.extract_text() for p in paginas)
    except Exception:  # noqa: BLE001 - otra clave o un PDF roto
        return None
    return any(_dice(n, dicho) for n in buscados)


def sin_quitados(s: Session, datos):
    """Lo que se enseña en pantalla: «una entidad social», sin el número de un nombre que ya no está."""
    if not NUMERADA.search(json.dumps(datos, ensure_ascii=False, default=str)):
        return datos
    vigentes = guardados(s)

    def limpiar(x):
        if isinstance(x, str):
            return NUMERADA.sub(lambda m: m[0] if vigentes.get(m[2]) else m[1], x)
        if isinstance(x, dict):
            return {k: limpiar(v) for k, v in x.items()}
        return [limpiar(v) for v in x] if isinstance(x, list) else x

    return limpiar(datos)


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
