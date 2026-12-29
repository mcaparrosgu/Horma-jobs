"""SQL del envío (spec 011, parte 2). La sesión (RLS) ya limita todo a su dueña."""
import json
from datetime import date, datetime

from sqlalchemy import text
from sqlalchemy.orm import Session

from horma.tools.regla_envio import DIAS_SIN_REPETIR_EMPRESA

_COLUMNAS = ("activo", "pausado", "filtros", "compatibilidad_minima", "tope_diario", "hora", "dias",
             "reutilizar", "permiso_trabajo", "guardar_datos")
_JSONB = ("filtros", "permiso_trabajo")


def ver(s: Session) -> dict | None:
    fila = s.execute(text("select * from envio_usuaria")).mappings().first()
    return dict(fila) if fila else None


def guardar(s: Session, usuaria_id: int, **campos) -> None:
    """Crea la fila si no existe y cambia solo lo que se pasa (nombres de columna fijos)."""
    assert set(campos) <= set(_COLUMNAS)
    s.execute(text("insert into envio_usuaria (usuaria_id) values (:u) on conflict do nothing"),
              {"u": usuaria_id})
    if not campos:
        return
    valores = {k: json.dumps(v, ensure_ascii=False) if k in _JSONB and v is not None else v
               for k, v in campos.items()}
    cambios = ", ".join(f"{k} = cast(:{k} as jsonb)" if k in _JSONB else f"{k} = :{k}" for k in campos)
    s.execute(text(f"update envio_usuaria set {cambios} where usuaria_id = :u"), {**valores, "u": usuaria_id})


def direccion(s: Session) -> str | None:
    """La parte local de su dirección de Horma; el dominio es de configuración."""
    return s.execute(text("select parte_local from direcciones_horma")).scalar_one_or_none()


def crear_direccion(s: Session, usuaria_id: int, parte: str) -> bool:
    """`False` si esa dirección ya es de otra o ella ya tiene una."""
    return s.execute(text("insert into direcciones_horma (usuaria_id, parte_local) values (:u, :p) "
                          "on conflict do nothing"), {"u": usuaria_id, "p": parte}).rowcount == 1


def consentido(s: Session, tipo: str, version: str) -> bool:
    return s.execute(text("select 1 from consentimientos where tipo = :t and version = :v "
                          "and retirado_en is null"), {"t": tipo, "v": version}).first() is not None


def retirar(s: Session, tipo: str) -> None:
    s.execute(text("update consentimientos set retirado_en = now() where tipo = :t and retirado_en is null"),
              {"t": tipo})


def apagar(s: Session, tipo: str) -> None:
    """Lo que para al retirar un consentimiento (RF-11.2d, 11.5c y 15.33)."""
    if tipo == "correo_ofertas":
        s.execute(text("update ajustes_perfil set correo_ofertas = 'nunca'"))
    elif tipo == "envio":
        s.execute(text("update envio_usuaria set activo = false"))
    elif tipo == "guardar_datos_envio":
        s.execute(text("update envio_usuaria set guardar_datos = false"))
        s.execute(text("delete from datos_envio"))
    elif tipo == "permiso_trabajo":
        s.execute(text("update envio_usuaria set permiso_trabajo = '{}'"))


def puestos(s: Session) -> list[dict]:
    return [dict(f) for f in s.execute(text(
        "select puesto, nivel, activo from puestos_envio where not eliminado "
        "order by nivel nulls last, id")).mappings().all()]


def sembrar_puesto(s: Session, usuaria_id: int, puesto: str, nivel: int | None, activo: bool) -> None:
    """Solo si no estaba: lo que ella activó, desactivó o eliminó no se pisa."""
    s.execute(text("insert into puestos_envio (usuaria_id, puesto, nivel, activo) values (:u, :p, :n, :a) "
                   "on conflict (usuaria_id, puesto) do nothing"),
              {"u": usuaria_id, "p": puesto, "n": nivel, "a": activo})


def fijar_puesto(s: Session, puesto: str, activo: bool) -> bool:
    return s.execute(text("update puestos_envio set activo = :a where puesto = :p and not eliminado"),
                     {"a": activo, "p": puesto}).rowcount == 1


def eliminar_puesto(s: Session, puesto: str) -> bool:
    return s.execute(text("update puestos_envio set eliminado = true, activo = false "
                          "where puesto = :p and not eliminado"), {"p": puesto}).rowcount == 1


def portales(s: Session) -> dict[str, dict]:
    return {f["portal"]: dict(f) for f in s.execute(text(
        "select portal, admitido, en_pausa from portales_envio")).mappings().all()}


def empresas_recientes(s: Session, sin_oferta: int | None = None) -> list[str]:
    return list(s.execute(text(
        "select o.empresa from candidaturas c join ofertas o on o.id = c.oferta_id "
        "where o.empresa is not null and c.creado_en > now() - make_interval(days => :d) "
        "and o.id is distinct from cast(:o as integer)"),
        {"d": DIAS_SIN_REPETIR_EMPRESA, "o": sin_oferta}).scalars())


def envio(s: Session, envio_id: int) -> dict | None:
    consulta = text("select * from envios where id = :i for update")
    fila = s.execute(consulta, {"i": envio_id}).mappings().first()
    return dict(fila) if fila else None


def cambiar(s: Session, envio_id: int, *, estado: str, pendientes: list, respuestas: list,
            origen: str | None = None) -> None:
    s.execute(text("update envios set estado = :e, pendientes = cast(:p as jsonb), "
                   "respuestas = cast(:r as jsonb), origen = coalesce(:o, origen) where id = :i"),
              {"i": envio_id, "e": estado, "o": origen, "p": json.dumps(pendientes, ensure_ascii=False),
               "r": json.dumps(respuestas, ensure_ascii=False)})


def parados(s: Session) -> list[dict]:
    return [dict(f) for f in s.execute(text(
        "select e.id, e.candidatura_id, e.pendientes, o.titulo, o.empresa, o.url from envios e "
        "join candidaturas c on c.id = e.candidatura_id join ofertas o on o.id = c.oferta_id "
        "where e.estado = 'pendiente_de_ti' order by e.creado_en, e.id")).mappings()]


def poner_dato(s: Session, usuaria_id: int, tipo: str, valor: bytes, envio_id: int | None) -> None:
    """`envio_id` None: guardado para otros envíos. Uno por tipo y destino."""
    s.execute(text("delete from datos_envio where tipo = :t and envio_id is not distinct from "
                   "cast(:e as integer)"), {"t": tipo, "e": envio_id})
    s.execute(text("insert into datos_envio (usuaria_id, tipo, valor, envio_id) values (:u, :t, :v, :e)"),
              {"u": usuaria_id, "t": tipo, "v": valor, "e": envio_id})


def datos_de(s: Session, envio_id: int) -> dict[str, bytes]:
    """Los guardados y los de este envío, que mandan."""
    return {f[0]: bytes(f[1]) for f in s.execute(text(
        "select tipo, valor from datos_envio where envio_id is null or envio_id = :e "
        "order by envio_id nulls first"), {"e": envio_id})}


def borrar_datos_de(s: Session, envio_id: int) -> None:
    s.execute(text("delete from datos_envio where envio_id = :e"), {"e": envio_id})


def crear_envio(s: Session, usuaria_id: int, candidatura_id: int, origen: str) -> int:
    """Una candidatura tiene un solo envío: repetirlo devuelve el mismo."""
    s.execute(text("insert into envios (usuaria_id, candidatura_id, origen) values (:u, :c, :o) "
                   "on conflict (candidatura_id) do nothing"),
              {"u": usuaria_id, "c": candidatura_id, "o": origen})
    return s.execute(text("select id from envios where candidatura_id = :c"),
                     {"c": candidatura_id}).scalar_one()


# --- Bloque D: avanzar y registrar (RF-11.11 a 11.13) -------------------------------------------------------
_AVANCE = ("estado", "motivo", "portal", "enlace_politica", "pdf", "cv_pdf", "carta_pdf", "captura",
           "coste", "pendientes", "respuestas", "preparado_en", "enviado_en")


def actualizar(s: Session, envio_id: int, **campos) -> None:
    """Cambia solo lo que se pasa (nombres de columna fijos)."""
    assert campos and set(campos) <= set(_AVANCE)
    jsonb = {"pendientes", "respuestas"}
    valores = {k: json.dumps(v, ensure_ascii=False) if k in jsonb else v for k, v in campos.items()}
    cambios = ", ".join(f"{k} = cast(:{k} as jsonb)" if k in jsonb else f"{k} = :{k}" for k in campos)
    s.execute(text(f"update envios set {cambios} where id = :i"), {**valores, "i": envio_id})


def por_avanzar(s: Session) -> list[dict]:
    return [dict(f) for f in s.execute(text("select * from envios_por_avanzar()")).mappings()]


def candidatura_de(s: Session, envio_id: int) -> dict | None:
    fila = s.execute(text("select c.* from envios e join candidaturas c on c.id = e.candidatura_id "
                          "where e.id = :i"), {"i": envio_id}).mappings().first()
    return dict(fila) if fila else None


def por_preparar_de(s: Session, candidatura_id: int) -> int | None:
    return s.execute(text("select id from envios where candidatura_id = :c and estado = 'preparando'"),
                     {"c": candidatura_id}).scalar()


def enviados_hoy(s: Session, huso: str) -> int:
    """Lo que falló no cuenta para el tope (RF-11.14)."""
    return s.execute(text(
        "select count(*) from envios where estado in ('enviando', 'enviada', 'sin_confirmar') "
        "and (enviado_en at time zone :h)::date = (now() at time zone :h)::date"), {"h": huso}).scalar_one()


def coste_de(s: Session, envio_id: int):
    return s.execute(text("select coalesce(sum(coste_acumulado), 0) from tareas "
                          "where tipo = 'envio' and entidad_id = :i"), {"i": envio_id}).scalar_one()


_REGISTRO = ("select e.id, e.candidatura_id, e.estado, e.modo, e.origen, e.portal, e.motivo, e.respuestas, "
             "e.enlace_politica, e.pdf, e.coste, e.creado_en, e.enviado_en, o.titulo, o.empresa, o.url, "
             "e.cv_pdf is not null as tiene_cv, e.carta_pdf is not null as tiene_carta, "
             "e.captura is not null as tiene_captura, r.id as respuesta_id, r.etiqueta as respuesta, "
             "r.contestado_en is not null as contestada "
             "from envios e join candidaturas c on c.id = e.candidatura_id "
             "join ofertas o on o.id = c.oferta_id "
             "left join lateral (select x.id, x.etiqueta, x.contestado_en from correos_entrantes x "
             "where x.envio_id = e.id "
             "and x.etiqueta <> 'otro' and x.deshecho_en is null "
             "order by x.recibido_en desc, x.id desc limit 1) r on true ")


def registro(s: Session) -> list[dict]:
    """Lo que ya salió, lo que espera su tanda y lo que le toca enviar a ella."""
    return [dict(f) for f in s.execute(text(
        _REGISTRO + "where e.estado in ('en_tanda', 'enviando', 'enviada', 'sin_confirmar', 'fallida', "
        "'enviala_tu') order by coalesce(e.enviado_en, e.creado_en) desc, e.id desc")).mappings()]


def fichero(s: Session, envio_id: int, columna: str) -> bytes | None:
    assert columna in ("cv_pdf", "carta_pdf", "captura")
    v = s.execute(text(f"select {columna} from envios where id = :i"), {"i": envio_id}).scalar()
    return bytes(v) if v is not None else None


# --- Bloque H: la tanda (RF-11.21 a 11.23b) -----------------------------------------------------------------
def horarios(s: Session) -> list[dict]:
    return [dict(f) for f in s.execute(text("select * from envio_horarios()")).mappings()]


def apagado_general(s: Session) -> bool:
    """El de las administradoras (RF-11.22b). Solo se lee con sesión del sistema."""
    return bool(s.execute(text("select valor from ajustes_sistema where clave = 'envio_apagado'")).scalar())


def hora_de_la_base(s: Session) -> datetime:
    """La misma que pone `actualizado_en`: el reloj del `worker` puede ir unos milisegundos aparte."""
    return s.execute(text("select now()")).scalar_one()


def apagar_general(s: Session, apagado: bool) -> None:
    s.execute(text("update ajustes_sistema set valor = :v where clave = 'envio_apagado'"),
              {"v": int(apagado)})


def tanda(s: Session, fecha: date) -> dict:
    fila = s.execute(text("select * from tandas_envio where fecha = :f"), {"f": fecha}).mappings().first()
    return dict(fila) if fila else {}


def marcar_tanda(s: Session, usuaria_id: int, fecha: date, columna: str, cuando: datetime) -> None:
    assert columna in ("preparada_en", "aviso_en", "lanzada_en")
    s.execute(text(f"insert into tandas_envio (usuaria_id, fecha, {columna}) values (:u, :f, :c) "
                   f"on conflict (usuaria_id, fecha) do update set {columna} = excluded.{columna}"),
              {"u": usuaria_id, "f": fecha, "c": cuando})


def en_marcha(s: Session) -> int:
    """Los que aún pueden salir: no se prepara por la regla más de lo que cabe en el tope."""
    return s.execute(text("select count(*) from envios where estado in "
                          "('preparando', 'pendiente_de_ti', 'en_tanda')")).scalar_one()


def por_regla_preparando(s: Session) -> int:
    return s.execute(text("select count(*) from envios where estado = 'preparando' "
                          "and origen = 'regla'")).scalar_one()


def sin_avisar(s: Session, tope: int) -> list[dict]:
    return [dict(f) for f in s.execute(text(
        "select e.id, e.enlace_politica, o.titulo, o.empresa from envios e "
        "join candidaturas c on c.id = e.candidatura_id join ofertas o on o.id = c.oferta_id "
        "where e.estado = 'en_tanda' and e.avisado_en is null "
        "order by (e.origen = 'regla'), e.id limit :t"), {"t": tope}).mappings()]


def avisados(s: Session, ids: list[int], cuando: datetime) -> None:
    s.execute(text("update envios set avisado_en = :c where id = any(:i)"), {"c": cuando, "i": ids})


def meter_en_la_tanda(s: Session, fecha: date, hueco: int) -> None:
    """Lo que ella pidió, primero; lo de la regla, solo si se le avisó la víspera (RF-11.21b)."""
    s.execute(text(
        "update envios set tanda_fecha = :f where id in (select id from envios where estado = 'en_tanda' "
        "and (origen <> 'regla' or avisado_en is not null) order by (origen = 'regla'), id limit :h)"),
        {"f": fecha, "h": max(0, hueco)})


def parar(s: Session, envio_id: int, porque: str, cuando: datetime) -> None:
    s.execute(text("update envios set estado = 'cancelada', parado_en = :c, parado_porque = :p "
                   "where id = :i"), {"i": envio_id, "p": porque, "c": cuando})


def ultimos_de_la_regla(s: Session, cuantos: int) -> list[bool]:
    """Los últimos de la regla que salieron o que ella paró: True, parado."""
    return list(s.execute(text(
        "select parado_en is not null from envios where origen = 'regla' and (parado_en is not null "
        "or estado in ('enviada', 'sin_confirmar')) order by coalesce(parado_en, enviado_en) desc, id desc "
        "limit :n"), {"n": cuantos}).scalars())


def portales_completos(s: Session) -> list[dict]:
    return [dict(f) for f in s.execute(text("select * from portales_envio order by portal")).mappings()]


def anotar_portal(s: Session, portal: str, **campos) -> None:
    assert set(campos) <= {"en_pausa", "comprobado_en", "fallos_seguidos", "ultimo_fallo"}
    s.execute(text("insert into portales_envio (portal) values (:p) on conflict (portal) do nothing"),
              {"p": portal})
    if campos:
        cambios = ", ".join(f"{k} = :{k}" for k in campos)
        s.execute(text(f"update portales_envio set {cambios} where portal = :p"), {**campos, "p": portal})


# --- Bloque F: el paso del navegador (RF-11.35d) ------------------------------------------------------------
def fijar_paso(s: Session, envio_id: int, paso: dict | None) -> None:
    s.execute(text("update envios set paso = cast(:p as jsonb) where id = :i"),
              {"i": envio_id, "p": None if paso is None else json.dumps(paso, ensure_ascii=False)})


def paso(s: Session, envio_id: int) -> dict | None:
    return s.execute(text("select paso from envios where id = :i"), {"i": envio_id}).scalar()


def pasos_en_curso(s: Session) -> list[dict]:
    """De quién es cada envío con un paso; en qué va se mira con la sesión de su dueña."""
    return [dict(f) for f in s.execute(text("select * from envio_pasos()")).mappings()]


def duena_del_paso(s: Session, envio_id: int) -> int | None:
    return s.execute(text("select usuaria_id from envio_pasos() where id = :i"), {"i": envio_id}).scalar()
