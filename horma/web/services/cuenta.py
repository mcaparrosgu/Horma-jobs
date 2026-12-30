"""Cuenta de la usuaria (spec 015, RF-15.8 a 15.16): descargar sus datos, pedir la baja, recuperarla y
borrarla del todo. Todo recorre `web/privacidad/registro.py`: sin cascadas ni listas a mano (RF-15.12).
"""
import base64
import io
import json
import zipfile
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from pathlib import Path
from uuid import UUID

from sqlalchemy import Engine, text

from horma.web import entidades, originales
from horma.web.cifrado import descifrar
from horma.web.db import sesion_de, sesion_sistema
from horma.web.privacidad.registro import TABLAS
from horma.web.repositories import cv as repo_cv
from horma.web.repositories import envios as repo_envios
from horma.web.services import candidaturas as servicio_candidaturas

# Columnas internas que no salen en la descarga: rutas del servidor y claves de ingesta.
INTERNAS = {"cv_archivos": {"ruta", "clave_envuelta"}, "ofertas": {"clave_id"}}
# PDF de las candidaturas: van como archivos, no como texto en el JSON.
FICHEROS = {"cv_pdf": "cv.pdf", "carta_pdf": "carta.pdf", "captura": "captura.html"}

LEEME = """Tus datos en Horma
==================

- datos/<tabla>.json: una entrada por cada cosa que Horma guarda de ti (perfil, candidaturas, preferencias,
  ofertas que añadiste, etc.), con todas sus filas.
- cv/: los archivos originales que has pedido guardar, tal como los subiste. De los demás documentos, Horma
  solo tiene el texto leído (datos/cv_archivos.json).
- candidaturas/<n>/: el CV y la carta en PDF de cada candidatura aprobada.
- cuenta.json: los datos de tu cuenta, tu contacto y tu identificador de Google.

Generado el {fecha}.
"""


def _valor(v):
    if isinstance(v, (bytes, bytearray, memoryview)):
        return base64.b64encode(bytes(v)).decode()
    if isinstance(v, (datetime, date, time)):
        return v.isoformat()
    if isinstance(v, Decimal):
        return float(v)
    if isinstance(v, UUID):
        return str(v)
    return v


def _filas(s, tabla, usuaria_id: int) -> list[dict]:
    sql = f"select * from {tabla.nombre} where usuaria_id = :u order by 1"
    return [dict(f) for f in s.execute(text(sql), {"u": usuaria_id}).mappings()]


def cuenta_json(fila) -> str:
    """`cuenta.json`: los datos de la cuenta, su contacto (nombre, correo, teléfono y dirección) y su
    identificador de Google (F27 H2, D-368): son suyos y solo los descarga ella tras entrar."""
    datos = {k: _valor(v) for k, v in dict(fila).items()}
    datos["contacto"] = datos.get("contacto") or {}
    return json.dumps(datos, ensure_ascii=False, indent=1)


def descargar(engine: Engine, usuaria_id: int, ahora: datetime | None = None) -> bytes:
    """El ZIP con todo lo suyo, en memoria. Ni una fila ni un archivo de otra usuaria (RLS y filtro)."""
    ahora = ahora or datetime.now()
    salida = io.BytesIO()
    with zipfile.ZipFile(salida, "w", zipfile.ZIP_DEFLATED) as z, sesion_de(engine, usuaria_id) as s:
        for t in TABLAS:
            filas = _filas(s, t, usuaria_id)
            limpias = []
            for f in filas:
                if t.nombre == "candidaturas":
                    f = {**f, **servicio_candidaturas.pdfs_sin_guardar(engine, usuaria_id, f["id"]),
                         **servicio_candidaturas.pdfs_en_el_ultimo_diseno(engine, usuaria_id, f["id"])}
                if t.nombre in ("candidaturas", "envios"):
                    for col, nombre in FICHEROS.items():
                        if f.get(col):
                            z.writestr(f"{t.nombre}/{f['id']}/{nombre}", entidades.abrir(f[col]))
                if t.nombre == "datos_envio":  # son suyos: se le dan legibles
                    f = {**f, "valor": descifrar(f["valor"])}
                limpias.append({k: _valor(v) for k, v in f.items()
                                if k not in INTERNAS.get(t.nombre, ()) and k not in FICHEROS})
            z.writestr(f"datos/{t.nombre}.json", json.dumps(limpias, ensure_ascii=False, indent=1))
            if t.nombre == "cv_archivos":
                for f in filas:
                    original = originales.leer(f["ruta"], f["clave_envuelta"])
                    if original is not None:
                        z.writestr(f"cv/{f['id']}-{Path(f['nombre_original']).name}", original)
        cuenta = s.execute(text("select id, creada_en, ultima_entrada, politica_version, politica_vista_en, "
                                "condiciones_version, condiciones_vistas_en, "
                                "contacto, google_sub, avisos_fin_pase from usuarias where id = :u"),
                         {"u": usuaria_id}).mappings().one()
        legibles = entidades.nombres(s)
        if legibles:   # sus nombres, legibles (RF-15.50)
            cuenta = {**cuenta, "contacto": {**cuenta["contacto"], "entidades": legibles}}
        elif cuenta["contacto"]:
            cuenta = {**cuenta, "contacto": {k: v for k, v in cuenta["contacto"].items() if k != "entidades"}}
        z.writestr("cuenta.json", cuenta_json(cuenta))
        z.writestr("LEEME.txt", LEEME.format(fecha=ahora.strftime("%d/%m/%Y")))
    return salida.getvalue()


# --- Baja, recuperación y borrado (RF-15.9 a 15.12) -------------------------------------------------------
DIAS_DE_GRACIA = 30


def consentimientos(engine: Engine, usuaria_id: int) -> list[dict]:
    """Los vigentes (RF-15.18): tipo, versión del texto que vio y cuándo lo dio."""
    with sesion_de(engine, usuaria_id) as s:
        filas = s.execute(text("select id, tipo, version, dado_en from consentimientos "
                               "where retirado_en is null order by dado_en")).mappings().all()
    return [{"id": f["id"], "tipo": f["tipo"], "version": f["version"], "dado_en": f["dado_en"].isoformat()}
            for f in filas]


def dar_consentimiento(engine: Engine, usuaria_id: int, tipo: str, version: str,
                       texto: str | None = None) -> None:
    """Lo da en un clic (RF-15.18); si ya lo tenía vigente con esa versión, no duplica la fila."""
    with sesion_de(engine, usuaria_id) as s:
        anotar_consentimiento(s, usuaria_id, tipo, version, texto)


def anotar_consentimiento(s, usuaria_id: int, tipo: str, version: str, texto: str | None = None) -> None:
    """Lo mismo, dentro de una sesión ya abierta: para darlo a la vez que lo que se basa en él."""
    ya = s.execute(text("select 1 from consentimientos where tipo = :t and version = :v "
                        "and retirado_en is null"), {"t": tipo, "v": version}).first()
    if not ya:
        s.execute(text("insert into consentimientos (usuaria_id, tipo, version, texto) "
                       "values (:u, :t, :v, :x)"),
                  {"u": usuaria_id, "t": tipo, "v": version, "x": texto})


def retirar_consentimiento(engine: Engine, usuaria_id: int, consentimiento_id: int) -> bool:
    """Un clic, sin pedir motivo (art. 7.3): queda con fecha de retirada y lo que se basaba en él para."""
    rutas: list[str] = []
    with sesion_de(engine, usuaria_id) as s:
        tipo = s.execute(text("update consentimientos set retirado_en = now() where id = :i "
                              "and retirado_en is null returning tipo"),
                         {"i": consentimiento_id}).scalar_one_or_none()
        if tipo:
            repo_envios.apagar(s, tipo)
        if tipo == "cv_original":  # RF-15.41: se borran todos sus originales, ya
            s.execute(text("update consentimientos set retirado_en = now() where tipo = :t "
                           "and retirado_en is null"), {"t": tipo})
            rutas = repo_cv.quitar_claves(s)
        if tipo == "nombre_entidad":  # RF-15.50: todos los nombres y sus copias, ya
            s.execute(text("update consentimientos set retirado_en = now() where tipo = :t "
                           "and retirado_en is null"), {"t": tipo})
            entidades.quitar(s, usuaria_id)
    originales.borrar_archivos(rutas)
    return tipo is not None


def versiones_vistas(engine: Engine, usuaria_id: int) -> tuple[str | None, str | None]:
    """La política y las condiciones que vio por última vez (RF-15.22, RF-19.22)."""
    with sesion_de(engine, usuaria_id) as s:
        return tuple(s.execute(text("select politica_vista(:u), condiciones_vistas(:u)"),
                               {"u": usuaria_id}).one())


def ver_textos(engine: Engine, usuaria_id: int, politica: str, condiciones: str) -> None:
    with sesion_de(engine, usuaria_id) as s:
        s.execute(text("select ver_politica(:u, :p), ver_condiciones(:u, :c)"),
                  {"u": usuaria_id, "p": politica, "c": condiciones})


def pedir_baja(engine: Engine, usuaria_id: int) -> None:
    """La cuenta se cierra ya: sus tareas pendientes se cancelan y no se encolan nuevas (RF-15.10)."""
    with sesion_de(engine, usuaria_id) as s:
        s.execute(text("select pedir_baja_cuenta(:u)"), {"u": usuaria_id})


def recuperar(engine: Engine, usuaria_id: int) -> None:
    with sesion_de(engine, usuaria_id) as s:
        s.execute(text("select recuperar_cuenta(:u)"), {"u": usuaria_id})


def estado_de_baja(engine: Engine, usuaria_id: int) -> dict:
    """Cuándo pidió la baja y cuándo se borrará (a los 30 días), o `None` si la cuenta sigue abierta."""
    with sesion_de(engine, usuaria_id) as s:
        pedida = s.execute(text("select baja_pedida_en from usuarias where id = :u"),
                           {"u": usuaria_id}).scalar_one_or_none()
    borrado = pedida + timedelta(days=DIAS_DE_GRACIA) if pedida else None
    return {"baja_pedida_en": pedida.isoformat() if pedida else None,
            "se_borra_el": borrado.date().isoformat() if borrado else None}


def borrar(engine: Engine, usuaria_id: int) -> None:
    """Borra todo lo suyo: recorre el registro de hojas a raíz en una transacción con su sesión (RLS);
    después, sus archivos y su fila, y deja solo la línea de `cuentas_borradas` (RF-15.11)."""
    with sesion_de(engine, usuaria_id) as s:
        rutas = [r for r in s.execute(text("select ruta from cv_archivos where usuaria_id = :u"),
                                      {"u": usuaria_id}).scalars()]
        for t in TABLAS:
            s.execute(text(f"delete from {t.nombre} where usuaria_id = :u"), {"u": usuaria_id})
    originales.borrar_archivos(rutas)
    with sesion_sistema(engine) as s:
        s.execute(text("select borrar_usuaria(:u)"), {"u": usuaria_id})


def avisar_inactivas(engine: Engine, ahora: datetime) -> int:
    """RF-15.16: a los 12 meses sin entrar anota el aviso; no hay canal de correo, así que no se envía nada
    y la cuenta se borra al mes (13 meses en total)."""
    with sesion_sistema(engine) as s:
        return s.execute(text("select avisar_inactivas(:a)"), {"a": ahora}).scalar_one()


def borrar_vencidas(engine: Engine, ahora: datetime) -> int:
    """Periódica `bajas`: borra las cuentas con más de 30 días de baja (y, en T19, las inactivas)."""
    with sesion_sistema(engine) as s:
        ids = list(s.execute(text("select * from cuentas_para_borrar(:a)"), {"a": ahora}).scalars())
    for usuaria_id in ids:
        borrar(engine, usuaria_id)
    return len(ids)
