"""SQL de fuentes, calificaciones, ejecuciones de ingesta y claves de API (todo en modo sistema)."""
import hashlib
import json
import secrets
from datetime import timedelta
from urllib.parse import urlsplit

from sqlalchemy import text
from sqlalchemy.orm import Session

from horma.schemas.fuente import CalificacionFuente, Fuente
from horma.tools import dominio
from horma.tools.buscar_ofertas import VIGENTE

CAMPOS_FUENTE = ("id, nombre, web, url, metodo, parametros, cabeceras, variable_clave, mapeo, activa, "
                 "auth_basica, detalle, cada_horas, atribucion, conector, via, pausa_s, licencia_abierta, "
                 "estado, motivo_estado, hosts, extracto, empleo_publico, origen")


# --- fuentes -----------------------------------------------------------------------------------
def _parametros_fuente(f: Fuente) -> dict:
    return {**f.model_dump(), "parametros": json.dumps(f.parametros),
            "cabeceras": json.dumps(f.cabeceras), "mapeo": json.dumps(f.mapeo),
            "auth_basica": json.dumps(f.auth_basica) if f.auth_basica else None,
            "detalle": json.dumps(f.detalle.model_dump()) if f.detalle else None}


def crear_fuente(s: Session, f: Fuente) -> int:
    return s.execute(text(
        "insert into fuentes (nombre, web, url, metodo, parametros, cabeceras, variable_clave, mapeo, "
        "activa, auth_basica, detalle, cada_horas, atribucion, conector, via, pausa_s, "
        "licencia_abierta, hosts, extracto, empleo_publico, origen) values (:nombre, :web, :url, :metodo, "
        "cast(:parametros as jsonb), cast(:cabeceras as jsonb), :variable_clave, cast(:mapeo as jsonb), "
        ":activa, cast(:auth_basica as jsonb), cast(:detalle as jsonb), :cada_horas, :atribucion, "
        ":conector, :via, :pausa_s, :licencia_abierta, :hosts, :extracto, :empleo_publico, :origen) "
        "returning id"),
        _parametros_fuente(f)).scalar_one()


def actualizar_fuente(s: Session, fuente_id: int, f: Fuente) -> bool:
    if f.activa:  # reactivar es empezar de cero: sus errores de antes no cuentan para pausarla
        s.execute(text(
            "update ejecuciones_ingesta set embudo = embudo || '{\"antes_de_reactivar\": true}' "
            "where fuente_id=:id and estado in ('hecha', 'error') and exists "
            "(select 1 from fuentes where id=:id and (not activa or estado <> 'activa'))"), {"id": fuente_id})
    return s.execute(text(
        "update fuentes set nombre=:nombre, web=:web, url=:url, metodo=:metodo, "
        "parametros=cast(:parametros as jsonb), cabeceras=cast(:cabeceras as jsonb), "
        "variable_clave=:variable_clave, mapeo=cast(:mapeo as jsonb), activa=:activa, "
        "auth_basica=cast(:auth_basica as jsonb), detalle=cast(:detalle as jsonb), "
        "cada_horas=:cada_horas, atribucion=:atribucion, conector=:conector, via=:via, "
        "pausa_s=:pausa_s, licencia_abierta=:licencia_abierta, hosts=:hosts, extracto=:extracto, "
        "empleo_publico=:empleo_publico, origen=:origen, "
        # Reactivarla es revisarla; con otra URL o parámetros, el cursor y el ETag ya no valen.
        "estado=case when :activa then 'activa' else estado end, "
        "motivo_estado=case when :activa then null else motivo_estado end, "
        "estado_incremental=case when url=:url and parametros=cast(:parametros as jsonb) "
        "then estado_incremental else cast('{}' as jsonb) end where id=:id"),
        {**_parametros_fuente(f), "id": fuente_id}).rowcount == 1


def fuente(s: Session, *, fuente_id: int | None = None, nombre: str | None = None) -> dict | None:
    fila = s.execute(text(f"select {CAMPOS_FUENTE} from fuentes where id=:i or nombre=:n"),
                     {"i": fuente_id, "n": nombre}).mappings().first()
    return dict(fila) if fila else None


def fuentes(s: Session) -> list[dict]:
    """Cada fuente con su última ejecución y la última calificación de su dominio."""
    filas = s.execute(text(f"select {CAMPOS_FUENTE} from fuentes order by nombre")).mappings().all()
    resultado = []
    for f in filas:
        d = dict(f)
        d["ultima_ejecucion"] = ultima_ejecucion(s, f["id"])
        d["ultima_completa"] = ultima_completa(s, f["id"])
        resultado.append(d)
    return resultado


def conocidas(s: Session, fuente_id: int) -> dict:
    """Lo que ya se sabe de una fuente: sus ofertas (id_externo → huella, y contrato, jornada y modalidad
    que constan como suyos) y su estado incremental. Lo que leyó el analizador no cuenta: así la
    fuente lo entrega aunque diga lo mismo y queda anotado (RF-14.43)."""
    filas = s.execute(text("select id_externo, huella, tipo_contrato, jornada, modalidad, de_fuente "
                           "from ofertas where fuente_id=:f "
                           "and id_externo is not null"), {"f": fuente_id}).all()
    estado = s.execute(text("select estado_incremental from fuentes where id=:f"),
                       {"f": fuente_id}).scalar_one()
    return {"ofertas": {x.id_externo: x.huella for x in filas}, "estado_incremental": estado,
            "datos": {x.id_externo: {k: v if k in x.de_fuente else None
                                     for k, v in (("contrato", x.tipo_contrato), ("jornada", x.jornada),
                                                  ("modalidad", x.modalidad))} for x in filas}}


def datos_por_fuente(s: Session) -> dict[int, dict]:
    """RF-14.43: de las ofertas vigentes de cada fuente, cuántas tienen cada dato y cuántas de ellas lo
    traen de la fuente; el resto lo leyó del texto."""
    columnas = (("contrato", "tipo_contrato"), ("jornada", "jornada"), ("modalidad", "modalidad"))
    cuentas = ", ".join(f"count({c}) as con_{k}, "
                        f"count({c}) filter (where '{k}' = any(de_fuente)) as fuente_{k}"
                        for k, c in columnas)
    filas = s.execute(text(f"select fuente_id, count(*) as total, {cuentas} from ofertas where "
                           f"usuaria_id is null and fuente_id is not null and {' and '.join(VIGENTE)} "
                           "group by fuente_id")).mappings().all()
    return {f["fuente_id"]: {"total": f["total"],
                             **{k: {"con": f[f"con_{k}"], "de_fuente": f[f"fuente_{k}"]}
                                for k, _ in columnas}}
            for f in filas}


def guardar_estado(s: Session, fuente_id: int, estado: dict) -> None:
    s.execute(text("update fuentes set estado_incremental=cast(:e as jsonb) where id=:f"),
              {"e": json.dumps(estado), "f": fuente_id})


def desactivar(s: Session, fuente_id: int) -> None:
    s.execute(text("update fuentes set activa=false where id=:f"), {"f": fuente_id})


def parar_fuente(s: Session, fuente_id: int, motivo: str) -> None:
    s.execute(text("update fuentes set activa=false, estado='no_apta', motivo_estado=:m where id=:f"),
              {"m": motivo, "f": fuente_id})


# --- calificaciones ----------------------------------------------------------------------------
COLUMNAS_CALIFICACION = (
    "id, url, condiciones_url, dominio, estado, apta, excluida_por_regla, permite_uso_automatizado, "
    "robots_permite, "
    "prohibe_copiar, limita_uso, pendiente_revisar, "
    "permiso_fecha, permiso_quien, permiso_cubre_pago, "
    "requiere_clave, motivos, citas, instrucciones_embebidas, motivo_error, creada_en, calificada_en")


def crear_calificacion(s: Session, url: str, dominio: str, condiciones_url: str | None = None) -> int:
    return s.execute(text("insert into calificaciones_fuente (url, dominio, condiciones_url) "
                          "values (:u, :d, :c) returning id"),
                     {"u": url, "d": dominio, "c": condiciones_url}).scalar_one()


def calificacion(s: Session, calificacion_id: int) -> dict | None:
    fila = s.execute(text(f"select {COLUMNAS_CALIFICACION} from calificaciones_fuente where id=:i"),
                     {"i": calificacion_id}).mappings().first()
    return dict(fila) if fila else None


def ultima_calificacion(s: Session, dominio: str) -> dict | None:
    fila = s.execute(text(f"select {COLUMNAS_CALIFICACION} from calificaciones_fuente "
                          # Con un «sí» anotado, manda él: recalificar no lo pisa (RF-14.16c).
                          "where dominio=:d and estado='hecha' "
                          "order by (permiso_fecha is not null) desc, id desc limit 1"),
                     {"d": dominio}).mappings().first()
    return dict(fila) if fila else None


def guardar_calificacion(s: Session, calificacion_id: int, c: CalificacionFuente) -> None:
    j = lambda v: json.dumps(v, ensure_ascii=False)  # noqa: E731
    s.execute(text(
        "update calificaciones_fuente set estado='hecha', apta=:apta, "
        "excluida_por_regla=:excluida, permite_uso_automatizado=:permite, robots_permite=:robots, "
        "prohibe_copiar=:copiar, limita_uso=:limita, pendiente_revisar=:revisar, "
        "requiere_clave=:clave, motivos=cast(:motivos as jsonb), citas=cast(:citas as jsonb), "
        "instrucciones_embebidas=cast(:instr as jsonb), calificada_en=now() where id=:id"),
        {"id": calificacion_id, "apta": c.apta, "excluida": c.excluida_por_regla,
         "permite": c.permite_uso_automatizado, "robots": c.robots_permite,
         "copiar": c.prohibe_copiar, "limita": c.limita_uso, "revisar": c.pendiente_revisar,
         "clave": c.requiere_clave, "motivos": j(c.motivos), "citas": j(c.citas),
         "instr": j(c.instrucciones_embebidas)})


def crear_calificacion_manual(s: Session, url: str, dominio: str, motivo: str, prohibe_copiar: bool,
                              permiso: dict | None = None) -> int:
    """Apta por decisión de la administradora (D-225): ya hecha, sin tarea ni modelo. `permiso`: el «sí»
    escrito, con `fecha`, `quien` y `cubre_pago`."""
    p = permiso or {}
    return s.execute(text(
        "insert into calificaciones_fuente (url, dominio, estado, apta, prohibe_copiar, motivos, "
        "calificada_en, permiso_fecha, permiso_quien, permiso_cubre_pago) values (:u, :d, 'hecha', true, :c, "
        "cast(:m as jsonb), now(), :pf, :pq, :pc) returning id"),
        {"u": url, "d": dominio, "c": prohibe_copiar, "m": json.dumps([motivo], ensure_ascii=False),
         "pf": p.get("fecha"), "pq": p.get("quien"), "pc": p.get("cubre_pago")}).scalar_one()


def marcar_error_calificacion(s: Session, calificacion_id: int, motivo: str) -> None:
    s.execute(text("update calificaciones_fuente set estado='error', motivo_error=:m where id=:i"),
              {"i": calificacion_id, "m": motivo[:500]})


# --- ejecuciones de ingesta -----------------------------------------------------------------------
COLUMNAS_EJECUCION = ("id, fuente_id, limite, estado, recibidas, nuevas, repetidas, errores, "
                    "motivo_error, creada_en, iniciada_en, terminada_en, completa, embudo")


def crear_ejecucion(s: Session, fuente_id: int, limite: int, en_curso: bool = False) -> dict:
    return dict(s.execute(text(
        f"insert into ejecuciones_ingesta (fuente_id, limite, estado, iniciada_en) values "
        f"(:f, :l, :e, case when :c then now() end) returning {COLUMNAS_EJECUCION}"),
        {"f": fuente_id, "l": limite, "e": "en_curso" if en_curso else "pendiente",
         "c": en_curso}).mappings().one())


MINUTOS_ATASCADA = 30
MINUTOS_ATASCADA_NAVEGADOR = 130  # sus pasadas duran hasta 120 min


def cerrar_atascadas(s: Session) -> int:
    """Cierra como error las ejecuciones que llevan más de 30 min «en curso» (130 si es de navegador;
    RF-10.14r)."""
    return s.execute(text(
        "update ejecuciones_ingesta e set estado='error', motivo_error='Se cortó sin terminar', "
        "terminada_en=now() from fuentes f where f.id = e.fuente_id and e.estado='en_curso' "
        "and e.iniciada_en < now() - make_interval("
        "mins => case when f.via = 'navegador' then :n else :m end)"),
        {"m": MINUTOS_ATASCADA, "n": MINUTOS_ATASCADA_NAVEGADOR}).rowcount


def _hosts(fila) -> set[str]:
    if fila["hosts"]:
        return set(fila["hosts"])
    urls = (fila["url"], (fila["detalle"] or {}).get("url"))
    return {h for u in urls if u and (h := urlsplit(u).hostname)}


def hosts_de_extracto(s: Session) -> set[str]:
    """Los hosts de las fuentes que solo dan extracto: su enlace devolvería el mismo extracto (RF-13.36)."""
    filas = s.execute(text("select hosts, url, detalle, web from fuentes where extracto")).mappings().all()
    return {h.casefold().removeprefix("www.") for f in filas
            for h in (*_hosts(f), urlsplit(f["web"]).hostname or "") if h}


def reclamar_ejecucion(s: Session, navegador: bool = False) -> dict | None:
    """La pendiente más antigua cuya fuente no comparte host con una en curso (RF-14.8). Las fuentes con
    navegador son solo del ingestor que lo tiene (RF-14.24)."""
    cerrar_atascadas(s)
    sql = ("select e.id, f.hosts, f.url, f.detalle from ejecuciones_ingesta e "
           "join fuentes f on f.id = e.fuente_id where e.estado = :e order by e.id")
    ocupados: set[str] = set()
    for en_curso in s.execute(text(sql), {"e": "en_curso"}).mappings():
        ocupados |= _hosts(en_curso)
    pendientes = sql.replace("order by", "and (f.via = 'navegador') = :n order by")
    for p in s.execute(text(pendientes + " for update of e skip locked"),
                       {"e": "pendiente", "n": navegador}).mappings().all():
        if not _hosts(p) & ocupados:
            return dict(s.execute(text(
                f"update ejecuciones_ingesta set estado='en_curso', iniciada_en=now() where id=:i "
                f"returning {COLUMNAS_EJECUCION}"), {"i": p["id"]}).mappings().one())
    return None


def fuentes_vencidas(s: Session, ahora, cada_horas: int, margen_minutos: int) -> list[int]:
    """Fuentes activas y aptas sin ejecución pendiente cuya última venció, o se cortó por tiempo.
    Apta: la última calificación de su dominio, o dato abierto con licencia expresa (D-104)."""
    filas = s.execute(text(
        "select f.id, f.web, f.licencia_abierta, u.creada_en, u.estado, "
        "coalesce((u.embudo->>'cortada')::boolean, false) "
        "cortada, "
        "coalesce(f.cada_horas, :c) * 60 - :m as minutos from fuentes f left join lateral ("
        "select creada_en, estado, embudo from ejecuciones_ingesta e where e.fuente_id = f.id "
        "order by id desc limit 1) u on true where f.activa order by f.id"),
        {"c": cada_horas, "m": margen_minutos}).mappings().all()
    return [f["id"] for f in filas
            if f["estado"] not in ("pendiente", "en_curso")
            and (f["creada_en"] is None or (f["cortada"] and f["estado"] == "hecha")
                 or ahora - f["creada_en"] >= timedelta(minutes=f["minutos"]))
            and (f["licencia_abierta"]
                 or ((c := ultima_calificacion(s, dominio.de_calificacion(f["web"]) or "")) and c["apta"]))]


def cerrar_ejecucion(s: Session, ejecucion_id: int, *, recibidas: int, nuevas: int, repetidas: int,
                   errores: int, motivo: str | None, completa: bool = False,
                   peticiones: dict | None = None) -> int | None:
    """Cierra la ejecución en curso y devuelve su fuente; None si no estaba en curso."""
    return s.execute(text(
        "update ejecuciones_ingesta set estado=:e, recibidas=:r, nuevas=:n, repetidas=:p, "
        "errores=:x, motivo_error=:m, terminada_en=now(), completa=:c, peticiones=cast(:h as jsonb) "
        "where id=:i and estado='en_curso' returning fuente_id"),
        {"i": ejecucion_id, "e": "error" if motivo else "hecha", "r": recibidas, "n": nuevas,
         "p": repetidas, "x": errores, "m": motivo[:500] if motivo else None, "c": completa,
         "h": json.dumps(peticiones or {})}).scalar_one_or_none()


def guardar_embudo(s: Session, ejecucion_id: int, embudo: dict) -> None:
    s.execute(text(
        "update ejecuciones_ingesta set embudo=cast(:m as jsonb) || jsonb_build_object('minutos', "
        "round(extract(epoch from terminada_en - iniciada_en) / 60, 1)) where id=:i"),
        {"m": json.dumps(embudo), "i": ejecucion_id})


def pasadas_buenas(s: Session, fuente_id: int, antes_de: int, n: int = 7) -> list[int]:
    """Lo descubierto en las últimas pasadas completas y sin aviso, de la más reciente a la más antigua."""
    return [int(x) for x in s.execute(text(
        "select coalesce((embudo->>'descubiertas')::int, 0) from ejecuciones_ingesta where fuente_id=:f "
        "and id < :i and estado='hecha' and completa and not coalesce((embudo->>'aviso')::boolean, false) "
        # En `sin_cambios` hay un recuento, salvo `true` si la fuente respondió 304 (esa no cuenta).
        "and coalesce(embudo->>'sin_cambios', '') <> 'true' order by id desc limit :n"),
        {"f": fuente_id, "i": antes_de, "n": n}).scalars()]


def ultimos_estados(s: Session, fuente_id: int, n: int = 3) -> list[str]:
    return list(s.execute(text(
        "select estado from ejecuciones_ingesta where fuente_id=:f and estado in ('hecha', 'error') "
        "and coalesce(embudo->>'antes_de_reactivar', '') <> 'true' order by id desc limit :n"),
        {"f": fuente_id, "n": n}).scalars())


def marcar_estado(s: Session, fuente_id: int, estado: str, motivo: str | None) -> None:
    s.execute(text("update fuentes set estado=:e, motivo_estado=:m, "
                   "activa=activa and :e <> 'pausada' where id=:f"),
              {"e": estado, "m": motivo, "f": fuente_id})


# --- exclusiones y ajustes (RF-14.22, RF-14.35) ------------------------------------------------
def excluidos(s: Session) -> list[str]:
    return list(s.execute(text("select dominio from exclusiones_ingesta order by dominio")).scalars())


def excluir_dominio(s: Session, dominio: str, motivo: str) -> None:
    s.execute(text("insert into exclusiones_ingesta (dominio, motivo) values (:d, :m) "
                   "on conflict (dominio) do update set motivo = excluded.motivo"),
              {"d": dominio, "m": motivo})


def incluir_dominio(s: Session, dominio: str) -> bool:
    return s.execute(text("delete from exclusiones_ingesta where dominio=:d"), {"d": dominio}).rowcount == 1


def ajustes_sistema(s: Session) -> list[dict]:
    return [{"clave": c, "valor": float(v), "fabrica": float(f)} for c, v, f in s.execute(text(
        "select clave, valor, fabrica from ajustes_sistema "
        "where clave <> 'envio_apagado' "   # los del gasto por usuaria (spec 017) van en Admin › Costes
        "and clave not in ('pase_dias', 'paquete_candidaturas', 'paquete_usd', 'gratuito_puntuar', "
        "'puntuar_dias_activa') "
        "and clave not like 'precio%' "
        "order by clave"))]


def guardar_ajuste(s: Session, clave: str, valor: float) -> bool:
    return s.execute(text("update ajustes_sistema set valor=:v where clave=:c"),
                     {"c": clave, "v": valor}).rowcount == 1


def ajuste(s: Session, clave: str) -> float:
    return float(s.execute(text("select valor from ajustes_sistema where clave=:c"),
                           {"c": clave}).scalar_one())


def ejecucion(s: Session, ejecucion_id: int) -> dict | None:
    fila = s.execute(text(f"select {COLUMNAS_EJECUCION} from ejecuciones_ingesta where id=:i"),
                     {"i": ejecucion_id}).mappings().first()
    return dict(fila) if fila else None


def ultima_ejecucion(s: Session, fuente_id: int) -> dict | None:
    fila = s.execute(text(f"select {COLUMNAS_EJECUCION} from ejecuciones_ingesta where fuente_id=:f "
                          "order by id desc limit 1"), {"f": fuente_id}).mappings().first()
    return dict(fila) if fila else None


def ultima_completa(s: Session, fuente_id: int) -> dict | None:
    fila = s.execute(text(f"select {COLUMNAS_EJECUCION} from ejecuciones_ingesta where fuente_id=:f "
                          "and completa and estado='hecha' order by id desc limit 1"),
                     {"f": fuente_id}).mappings().first()
    return dict(fila) if fila else None


def ejecucion_reciente(s: Session, fuente_id: int, horas: int) -> bool:
    """¿Hubo una ejecución (que no acabara en error) en las últimas `horas`?"""
    return s.execute(text(
        "select exists(select 1 from ejecuciones_ingesta where fuente_id=:f and estado <> 'error' "
        "and creada_en > now() - make_interval(hours => :h))"), {"f": fuente_id, "h": horas}).scalar_one()


def ejecuciones_con_error(s: Session, n: int = 10) -> list[dict]:
    filas = s.execute(text(
        "select c.id, f.nombre as fuente, c.motivo_error, c.terminada_en from ejecuciones_ingesta c "
        "join fuentes f on f.id = c.fuente_id where c.estado='error' order by c.id desc limit :n"),
        {"n": n}).mappings().all()
    return [dict(f) for f in filas]


# --- claves de API -----------------------------------------------------------------------------
def _hash(clave: str) -> str:
    return hashlib.sha256(clave.encode("utf-8")).hexdigest()


def crear_clave(s: Session, nombre: str, alcance: str) -> tuple[int, str, str]:
    """Devuelve (id, clave en claro, prefijo). La clave en claro no se guarda nunca."""
    clave = "hk_" + secrets.token_urlsafe(32)
    prefijo = clave[:10]
    cid = s.execute(text("insert into claves_api (nombre, prefijo, hash, alcance) "
                         "values (:n, :p, :h, :a) returning id"),
                    {"n": nombre, "p": prefijo, "h": _hash(clave), "a": alcance}).scalar_one()
    return cid, clave, prefijo


def buscar_clave(s: Session, clave: str) -> dict | None:
    fila = s.execute(text("select id, alcance from claves_api where hash=:h and revocada_en is null"),
                     {"h": _hash(clave)}).mappings().first()
    return dict(fila) if fila else None


def claves(s: Session) -> list[dict]:
    filas = s.execute(text("select id, nombre, prefijo, alcance, creada_en, revocada_en "
                           "from claves_api order by id desc")).mappings().all()
    return [dict(f) for f in filas]


def revocar_clave(s: Session, clave_id: int) -> bool:
    return s.execute(text("update claves_api set revocada_en=now() where id=:i "
                          "and revocada_en is null"), {"i": clave_id}).rowcount == 1
