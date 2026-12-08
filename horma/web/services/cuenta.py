"""Cuenta de la usuaria (spec 015, RF-15.8 a 15.16): descargar sus datos, pedir la baja, recuperarla y
borrarla del todo. Todo recorre `web/privacidad/registro.py`: sin cascadas ni listas a mano (RF-15.12).
"""
import base64
import io
import json
import zipfile
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

from sqlalchemy import Engine, text

from horma.web.db import sesion_de
from horma.web.privacidad.registro import TABLAS
from horma.web.services.cv import carpeta

# Columnas internas que no salen en la descarga: rutas del servidor y claves de ingesta.
INTERNAS = {"cv_archivos": {"ruta"}, "ofertas": {"clave_id"}}
# PDF de las candidaturas: van como archivos, no como texto en el JSON.
PDFS = {"cv_pdf": "cv.pdf", "carta_pdf": "carta.pdf"}

LEEME = """Tus datos en Horma
==================

- datos/<tabla>.json: una entrada por cada cosa que Horma guarda de ti (perfil, candidaturas, preferencias,
  ofertas que añadiste, etc.), con todas sus filas.
- cv/: los archivos de CV que subiste, tal como los subiste.
- candidaturas/<n>/: el CV y la carta en PDF de cada candidatura.
- cuenta.json: los datos de tu cuenta.

Generado el {fecha}.
"""


def _valor(v):
    if isinstance(v, (bytes, bytearray, memoryview)):
        return base64.b64encode(bytes(v)).decode()
    if isinstance(v, (datetime, date)):
        return v.isoformat()
    if isinstance(v, Decimal):
        return float(v)
    return v


def _filas(s, tabla, usuaria_id: int) -> list[dict]:
    if tabla.via == "hilo":
        sql = (f"select * from {tabla.nombre} where thread_id in "
               "(select 'candidatura-' || id from candidaturas where usuaria_id = :u) order by 1")
    else:
        sql = f"select * from {tabla.nombre} where usuaria_id = :u order by 1"
    return [dict(f) for f in s.execute(text(sql), {"u": usuaria_id}).mappings()]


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
                    for col, nombre in PDFS.items():
                        if f.get(col):
                            z.writestr(f"candidaturas/{f['id']}/{nombre}", bytes(f[col]))
                limpias.append({k: _valor(v) for k, v in f.items()
                                if k not in INTERNAS.get(t.nombre, ()) and k not in PDFS})
            z.writestr(f"datos/{t.nombre}.json", json.dumps(limpias, ensure_ascii=False, indent=1))
            if t.nombre == "cv_archivos":
                for f in filas:
                    archivo = Path(carpeta()) / f["ruta"]
                    if archivo.is_file():
                        z.writestr(f"cv/{f['id']}-{Path(f['nombre_original']).name}", archivo.read_bytes())
        cuenta = s.execute(text("select id, creada_en, ultima_entrada, politica_version, politica_vista_en "
                                "from usuarias where id = :u"), {"u": usuaria_id}).mappings().one()
        z.writestr("cuenta.json", json.dumps({k: _valor(v) for k, v in cuenta.items()}, ensure_ascii=False,
                                             indent=1))
        z.writestr("LEEME.txt", LEEME.format(fecha=ahora.strftime("%d/%m/%Y")))
    return salida.getvalue()
