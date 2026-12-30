"""Único lugar donde se escribe SQL sobre ofertas y su origen. El catálogo se escribe en modo sistema."""
import json
import re

from pydantic import HttpUrl, TypeAdapter, ValidationError
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from horma.schemas.oferta import Auditoria, Oferta, Salario
from horma.schemas.taxonomia import Taxonomia
from horma.tools import huella_blanda
from horma.tools.normalizar import huella, huella_analisis
from horma.tools.normalizar_oferta import normalizar_oferta
from horma.tools.normalizar_titulo import es_generico, normalizar_titulo, variantes_genero
from horma.tools.sinonimos_puestos import otras_formas

COLUMNAS_LISTA = (
    "o.id, o.estado, o.motivo_error, o.titulo, o.empresa, o.ubicacion, o.remoto, o.modalidad, o.contrato, "
    "o.salario_minimo, o.salario_maximo, o.salario_moneda, o.idiomas, o.fecha_publicacion, o.url, "
    "o.instrucciones_embebidas, o.fantasma, o.motivos_fantasma, o.fraude, o.senales_fraude, "
    "o.dominio_empresa, o.empresa_validada, o.salario_publicado, o.salario_rango, "
    "o.frase_pedir_salario, o.sector, o.familia, o.nivel, o.stack, o.recomendable, o.creada_en, "
    "o.usuaria_id is not null as propia, f.nombre as fuente")


# La oferta `o` y las alertas (spec 011, RF-11.36): la de una alerta no cuenta como «Añadida por ti», y la del
# catálogo que casa con una suya lleva su portal (la RLS solo le deja ver las suyas).
COLUMNAS_ALERTA = (
    "o.usuaria_id is not null and o.alerta_portal is null as propia, "
    "o.alerta_portal is not null as resumen_de_alerta, "
    "coalesce(o.alerta_portal, (select x.alerta_portal from ofertas x where x.repetida_de = o.id "
    "and x.alerta_portal is not null order by x.id limit 1)) as alerta_portal")


def _dominio(url: str | None) -> str | None:
    m = re.match(r"https?://([^/:?#]+)", url or "", re.I)
    return re.sub(r"^www\.", "", m.group(1).lower()) if m else None


def marcar_fuente_desconocida(filas: list[dict], s_sistema: Session) -> list[dict]:
    """RF-8.3f: una oferta propia es de «fuente no reconocida» si su dirección no es de ninguna fuente del
    banco de Horma (dominio o subdominio) o si no tiene dirección. `fuentes` solo la lee el sistema."""
    dominios = {d for (w,) in s_sistema.execute(text("select web from fuentes")).all() if (d := _dominio(w))}
    for f in filas:
        d = _dominio(f.get("url"))
        f["fuente_desconocida"] = bool(f.get("propia")) and not (
            d and any(d == x or d.endswith("." + x) for x in dominios))
    return filas


def _existente(s: Session, fuente_id, clave_id, id_externo) -> dict | None:
    if not id_externo or not (fuente_id or clave_id):
        return None
    if fuente_id:
        sql = "select id, estado from ofertas where fuente_id=:f and id_externo=:e"
    else:
        sql = "select id, estado from ofertas where fuente_id is null and clave_id=:c and id_externo=:e"
    fila = s.execute(text(sql), {"f": fuente_id, "c": clave_id, "e": id_externo}).mappings().first()
    return dict(fila) if fila else None


def _propia_igual(s: Session, usuaria_id: int, texto: str) -> dict | None:
    """Oferta propia de esa usuaria con el mismo texto (por huella). Una que falló no cuenta: se reintenta."""
    fila = s.execute(text("select id, estado from ofertas where usuaria_id=:u and huella=:h "
                          "and estado <> 'error' order by id limit 1"),
                     {"u": usuaria_id, "h": huella(texto)}).mappings().first()
    return dict(fila) if fila else None


def propias_con_url(s: Session, usuaria_id: int) -> list[dict]:
    """Las ofertas propias que tienen dirección (para reconocer una URL ya añadida, RF-11.29)."""
    return [dict(r) for r in s.execute(text(
        "select id, url, titulo, creada_en from ofertas where usuaria_id=:u and url is not null order by id"),
        {"u": usuaria_id}).mappings()]


def actualizar_texto(s: Session, oferta_id: int, texto: str) -> None:
    """Una relectura trajo otro texto: se vuelve a analizar, sin su análisis ni sus notas (RF-11.29)."""
    s.execute(text("update ofertas set texto_crudo=:t, huella=:h, estado='pendiente', motivo_error=null "
                   "where id=:i"), {"t": texto, "h": huella(texto), "i": oferta_id})


def borrar_notas(s: Session, oferta_id: int) -> None:
    """Las notas de compatibilidad de una oferta propia (sesión suya: la RLS de `matches` es suya)."""
    s.execute(text("delete from matches where oferta_id=:i"), {"i": oferta_id})


def huella_y_estado_propia(s: Session, oferta_id: int, usuaria_id: int) -> tuple[str, str] | None:
    """(huella, estado) de la oferta propia, o None si no existe o no es suya."""
    fila = s.execute(text("select huella, estado from ofertas where id=:i and usuaria_id=:u"),
                     {"i": oferta_id, "u": usuaria_id}).first()
    return (fila[0], fila[1]) if fila else None


def crear(s: Session, texto: str, *, fuente_id: int | None = None, clave_id: int | None = None,
          id_externo: str | None = None, url: str | None = None,
          usuaria_id: int | None = None, caduca_en=None,
          atribucion: str | None = None) -> tuple[int, str, bool]:
    """Guarda la oferta cruda. Devuelve (id, estado, nueva); idempotente por origen + id_externo."""
    if (previa := _existente(s, fuente_id, clave_id, id_externo)):
        return previa["id"], previa["estado"], False
    if usuaria_id is not None and (previa := _propia_igual(s, usuaria_id, texto)):
        return previa["id"], previa["estado"], False  # la misma oferta pegada otra vez: no se duplica
    try:
        with s.begin_nested():
            oid = s.execute(text(
                "insert into ofertas (texto_crudo, fuente_id, clave_id, id_externo, url, huella, usuaria_id, "
                "caduca_en, atribucion) values (:t, :f, :c, :e, :u, :h, :d, :x, :a) returning id"),
                {"t": texto, "f": fuente_id, "c": clave_id, "e": id_externo, "u": url,
                 "h": huella(texto), "d": usuaria_id, "x": caduca_en, "a": atribucion}).scalar_one()
    except IntegrityError:  # otra petición la insertó a la vez
        previa = _existente(s, fuente_id, clave_id, id_externo)
        return previa["id"], previa["estado"], False
    return oid, "pendiente", True


_PALABRA_CONTRATO = {"practicas": "prácticas"}  # como se escribe en `contrato`


def datos_de_fuente(s: Session, oferta_id: int, d: dict, *, exactos: bool = False) -> None:
    """Contrato, jornada y modalidad que da la fuente (RF-14.38, RF-14.39). Con `exactos`, la oferta se va a
    analizar otra vez y parte de lo que la fuente da ahora: lo que no da queda vacío."""
    contrato, modalidad = d.get("contrato"), d.get("modalidad")
    valores = {"tipo_contrato": contrato, "contrato": _PALABRA_CONTRATO.get(contrato, contrato),
               "jornada": d.get("jornada"), "modalidad": modalidad,
               "remoto": None if modalidad is None else modalidad == "remoto"}
    cambios = ", ".join(f"{c}=:{c}" if exactos else f"{c}=coalesce(:{c}, {c})" for c in valores)
    dados = [k for k in ("contrato", "jornada", "modalidad") if d.get(k)]
    anotados = "cast(:dados as text[])"
    if not exactos:
        anotados = f"array(select distinct unnest(de_fuente || {anotados}))"
    s.execute(text(f"update ofertas set {cambios}, de_fuente={anotados} where id=:i"),
              {"i": oferta_id, "dados": dados, **valores})


def marcar_ingesta(s: Session, oferta_id: int, m: dict) -> None:
    """Marcas de la fuente, lugar y plazo de una oferta recién entrada; si su URL de candidatura (o su id de
    ATS) ya está en otra, queda agrupada como repetida, sin borrarla (RF-14.13)."""
    s.execute(text(
        "update ofertas set sin_texto_completo=:x, sin_copiar=:s, empleo_publico=:p, url_candidatura=:u, "
        "municipio_ine=:m, provincia_ine=:r, comunidad_ine=:c, publicada_en=:pub, "
        "vigente_hasta=now() + make_interval(hours => :h), "
        "repetida_de=(select id from ofertas o where o.usuaria_id is null and o.id <> :i "
        "and o.url_candidatura = cast(:u as text) and o.repetida_de is null order by o.id limit 1) where "
        "id=:i"),
        {"i": oferta_id, "x": m["sin_texto_completo"], "s": m["sin_copiar"], "p": m["empleo_publico"],
         "u": m["url_candidatura"], "m": m.get("municipio_ine"), "r": m.get("provincia_ine"),
         "c": m.get("comunidad_ine"), "pub": m.get("publicada_en"),
         "h": m["horas_de_vigencia"]})


_ANALISIS = ("titulo, empresa, ubicacion, remoto, modalidad, contrato, salario_minimo, salario_maximo, "
             "salario_moneda, idiomas, requisitos, fecha_publicacion, instrucciones_embebidas, fantasma, "
             "motivos_fantasma, fraude, senales_fraude, dominio_empresa, empresa_validada, "
             "salario_publicado, salario_rango, frase_pedir_salario, sector, familia, nivel, stack, pais, "
             "tipo_contrato, jornada, idiomas_norm, salario_anual_eur_min, salario_anual_eur_max, "
             "titulo_norm")
DIAS_HUELLA_BLANDA = 30
_DE_FUENTE = ("contrato", "tipo_contrato", "jornada", "modalidad", "remoto")  # la suya gana a la heredada


def heredar_analisis(s: Session, original_id: int) -> int:
    """Las repetidas de una oferta ya analizada y aún pendientes toman su análisis, sin pasar por el modelo
    (RF-14.13). Siguen agrupadas y escondidas mientras el original esté abierto."""
    return s.execute(text(
        "update ofertas r set estado='procesada', analisis='hecho', motivo_error=null, procesada_en=now(), "
        + ", ".join(f"{c}=coalesce(r.{c}, o.{c})" if c in _DE_FUENTE else f"{c}=o.{c}"
                    for c in _ANALISIS.split(", ")) +
        " from ofertas o where o.id=:o and o.analisis='hecho' and o.estado='procesada' "
        "and r.repetida_de=o.id and r.analisis='pendiente' and r.usuaria_id is null"),
        {"o": original_id}).rowcount


def agrupar_blanda(s: Session, oferta_id: int, fuente_id: int, clave: str) -> None:
    """Huella blanda (RF-14.13, D-247): empresa + título + municipio iguales en otra fuente y en 30 días. Solo
    si al menos una de las dos es de un portal o agregador; manda la directa, luego el portal y al final el
    agregador. La que pierde queda «repetida», sin borrarla, y toma el análisis de la que manda."""
    s.execute(text("update ofertas set huella_blanda=:k where id=:i"), {"k": clave, "i": oferta_id})
    mia = s.execute(text(
        "select f.origen, o.repetida_de from ofertas o join fuentes f on f.id=o.fuente_id where o.id=:i"),
        {"i": oferta_id}).one()
    if mia.repetida_de is not None:  # ya agrupada por la URL de candidatura
        return
    rango = huella_blanda.RANGO
    candidatas = [c for c in s.execute(text(
        "select o.id, f.origen from ofertas o join fuentes f on f.id=o.fuente_id "
        "where o.huella_blanda=:k and o.id<>:i and o.fuente_id<>:f and o.usuaria_id is null "
        "and o.cerrada_en is null and o.repetida_de is null "
        "and o.creada_en > now() - make_interval(days => :d) order by o.id"),
        {"k": clave, "i": oferta_id, "f": fuente_id, "d": DIAS_HUELLA_BLANDA}).all()
        if mia.origen != "directa" or c.origen != "directa"]  # dos con id de ATS son vacantes distintas
    if not candidatas:
        return
    mejor = min(candidatas, key=lambda c: (rango[c.origen], c.id))
    if rango[mia.origen] < rango[mejor.origen]:  # la nueva manda: las que ya había pasan a repetidas
        ids = [c.id for c in candidatas]
        s.execute(text("update ofertas set repetida_de=:n where id = any(:c) or repetida_de = any(:c)"),
                  {"n": oferta_id, "c": ids})
        return
    s.execute(text("update ofertas set repetida_de=:m where id=:i"), {"m": mejor.id, "i": oferta_id})
    heredar_analisis(s, mejor.id)


def agrupadas(s: Session, fuente_id: int) -> int:
    return s.execute(text("select count(*) from ofertas where fuente_id=:f and repetida_de is not null "
                          "and cerrada_en is null"), {"f": fuente_id}).scalar_one()


def cambio_de_fuente(s: Session, oferta_id: int, texto: str, url: str | None, caduca_en) -> str | None:
    """La fuente vuelve a entregar una oferta con otro contenido (D-174). Devuelve None si no cambió, «datos»
    si
    basta con guardarlo y «reanalizar» si cambió algo que el análisis lee. Sigue visible con el análisis
    anterior."""
    f = s.execute(text("select texto_crudo, huella, huella_analisis, sin_copiar, url, caduca_en, estado "
                       "from ofertas where id=:i for update"),
                  {"i": oferta_id}).mappings().one()
    igual = f["huella"] == huella(texto) and (caduca_en is None or caduca_en == f["caduca_en"])
    if igual and (url is None or url == f["url"]):
        return None
    anterior = f["huella_analisis"] if not f["texto_crudo"] else huella_analisis(f["texto_crudo"])
    nueva = huella_analisis(texto)
    reanalizar = f["estado"] == "error" or anterior != nueva
    # «Sin copiar» ya borrada: si no hay que analizar otra vez, el texto no vuelve (RF-14.16b).
    borrada = f["sin_copiar"] and not f["texto_crudo"] and not reanalizar
    s.execute(text(
        "update ofertas set texto_crudo=:t, huella=:h, url=coalesce(:u, url), caduca_en=:x, "
        "huella_analisis=:a, "
        "analisis=case when :r then 'pendiente' else analisis end, "
        "estado=case when estado='error' and :r then 'pendiente' else estado end where id=:i"),
        {"t": "" if borrada else texto, "h": huella(texto), "u": url, "x": caduca_en, "r": reanalizar,
         "a": nueva if borrada else None, "i": oferta_id})
    return "reanalizar" if reanalizar else "datos"


def caducar_notas(s: Session, oferta_id: int) -> None:
    """Las notas de una oferta del catálogo que se está reanalizando: se borran, salvo las que su usuaria
    corrigió, que se conservan y se vuelven a puntuar."""
    s.execute(text("delete from matches where oferta_id=:i and correccion is null"), {"i": oferta_id})
    s.execute(text("update matches set huella_perfil=null where oferta_id=:i"), {"i": oferta_id})


def vigencia_para_redactar(s: Session, oferta_id: int) -> dict:
    """Lo que se mira antes de puntuar una o redactar (RF-14.20): las añadidas no caducan solas."""
    return dict(s.execute(text(
        "select usuaria_id is not null as propia, url, cerrada_en is not null "
        "or ((usuaria_id is null or alerta_portal is not null) and (coalesce(vigente_hasta < now(), false) "
        "or coalesce(caduca_en < now(), false))) as cerrada from ofertas where id=:i"),
        {"i": oferta_id}).mappings().one())


def conectores_de(s: Session, ids: list[int]) -> dict[int, str]:
    """El conector de la fuente que leyó cada oferta (RF-11.41b); no salen las que no tienen fuente ni las
    propias, que la sesión de sistema no ve. `fuentes` solo la lee el sistema."""
    return dict(s.execute(text(
        "select o.id, f.conector from ofertas o join fuentes f on f.id = o.fuente_id "
        "where o.id = any(cast(:ids as int[]))"), {"ids": list(ids)}).all())


def conector_de(s: Session, oferta_id: int) -> str | None:
    return conectores_de(s, [oferta_id]).get(oferta_id)


def para_original(s: Session, oferta_id: int) -> dict | None:
    """Lo que decide si se lee la original al preparar una candidatura (RF-13.36): dirección, marcas de
    extracto o «sin copiar», si es propia y si ya no está abierta."""
    f = s.execute(text(
        "select usuaria_id is not null as propia, alerta_portal is not null as de_alerta, url, "
        "sin_texto_completo, sin_copiar, "
        "cerrada_en is not null or ((usuaria_id is null or alerta_portal is not null) "
        "and (coalesce(vigente_hasta < now(), false) "
        "or coalesce(caduca_en < now(), false))) as cerrada from ofertas where id=:i"),
        {"i": oferta_id}).mappings().first()
    return dict(f) if f else None


def para_procesar(s: Session, oferta_id: int) -> dict:
    """Lo que necesita el flujo: texto, fuente, url y si el mismo texto ya entró antes. Solo cuenta
    dentro de la misma dueña (o dentro del catálogo común): la oferta de otra usuaria no la hace repetida."""
    fila = s.execute(text(
        "select o.texto_crudo, o.url, f.nombre as fuente, o.usuaria_id is not null as propia, "
        "o.tipo_contrato, o.jornada, o.modalidad, "
        "exists(select 1 from ofertas p "
        "where p.huella = o.huella and p.id < o.id "
        "and p.usuaria_id is not distinct from o.usuaria_id) as repetida "
        "from ofertas o left join fuentes f on f.id = o.fuente_id where o.id=:i"),
        {"i": oferta_id}).mappings().one()
    # Antes de analizarse, solo la fuente ha podido escribirlos (RF-14.38).
    de_fuente = {"contrato": _PALABRA_CONTRATO.get(fila["tipo_contrato"], fila["tipo_contrato"]),
                 "jornada": fila["jornada"], "modalidad": fila["modalidad"]}
    return {"texto": fila["texto_crudo"], "url": fila["url"], "fuente": fila["fuente"],
            "repetida": fila["repetida"], "propia": fila["propia"],
            "de_fuente": {} if fila["propia"] else {k: v for k, v in de_fuente.items() if v}}


def guardar(s: Session, oferta_id: int, o: Oferta, origenes: list[tuple[str, str]]) -> None:
    sal, a, t = o.salario, o.auditoria, o.taxonomia
    j = lambda v: json.dumps(v, ensure_ascii=False)  # noqa: E731
    texto = s.execute(text("select texto_crudo from ofertas where id=:i"), {"i": oferta_id}).scalar_one()
    n = normalizar_oferta(o, texto)  # país, contrato, idiomas y sueldo anual para filtrar (P16)
    if s.execute(text("select usuaria_id is null and analisis <> 'hecho' from ofertas where id=:i"),
                 {"i": oferta_id}).scalar_one():
        caducar_notas(s, oferta_id)  # antes de marcarla «hecho»: la RLS solo deja verlas mientras no lo está
    s.execute(text(
        "update ofertas set estado='procesada', analisis='hecho', motivo_error=null, procesada_en=now(), "
        "titulo=:titulo, empresa=:empresa, ubicacion=:ubicacion, remoto=:remoto, modalidad=:modalidad, "
        "contrato=:contrato, salario_minimo=:smin, salario_maximo=:smax, salario_moneda=:smon, "
        "idiomas=cast(:idiomas as jsonb), requisitos=cast(:req as jsonb), fecha_publicacion=:fecha, "
        "url=coalesce(:url, url), instrucciones_embebidas=cast(:instr as jsonb), "
        "fantasma=:fantasma, motivos_fantasma=cast(:motivos as jsonb), fraude=:fraude, "
        "senales_fraude=cast(:senales as jsonb), dominio_empresa=:dominio, "
        "empresa_validada=:validada, salario_publicado=:publicado, salario_rango=:rango, "
        "frase_pedir_salario=:frase, sector=:sector, familia=:familia, nivel=:nivel, "
        "stack=cast(:stack as jsonb), persona_seleccion=cast(:persona as jsonb), pais=:pais, "
        "tipo_contrato=:tcontrato, jornada=coalesce(jornada, :jornada), "
        "idiomas_norm=cast(:idiomas_norm as text[]), salario_anual_eur_min=:anual_min, "
        "salario_anual_eur_max=:anual_max, titulo_norm=:titulo_norm where id=:id"),
        {"id": oferta_id, "titulo": o.titulo, "empresa": o.empresa, "ubicacion": o.ubicacion,
         "remoto": o.remoto, "modalidad": o.modalidad,
         "contrato": o.contrato, "smin": sal.minimo if sal else None,
         "smax": sal.maximo if sal else None, "smon": sal.moneda if sal else None,
         "persona": j(o.persona_seleccion.model_dump(mode="json")) if o.persona_seleccion else None,
         "idiomas": j(o.idiomas), "req": j(o.requisitos), "fecha": o.fecha_publicacion,
         "url": str(o.url) if o.url else None, "instr": j(o.instrucciones_embebidas),
         "fantasma": a.fantasma, "motivos": j(a.motivos_fantasma), "fraude": a.fraude,
         "senales": j(a.senales_fraude), "dominio": a.dominio_empresa,
         "validada": a.empresa_validada, "publicado": a.salario_publicado, "rango": a.salario_rango,
         "frase": a.frase_pedir_salario, "sector": t.sector, "familia": t.familia,
         "nivel": t.nivel, "stack": j(t.stack), "pais": n.pais, "tcontrato": n.tipo_contrato,
         "jornada": n.jornada,
         "idiomas_norm": n.idiomas, "anual_min": n.salario_anual_eur_min,
         "anual_max": n.salario_anual_eur_max,
         "titulo_norm": normalizar_titulo(o.titulo)})
    s.execute(text("delete from origen where entidad='oferta' and entidad_id=:i and usuaria_id is null"),
              {"i": oferta_id})
    for campo, fragmento in origenes:
        s.execute(text("insert into origen (entidad, entidad_id, campo, fragmento) "
                       "values ('oferta', :i, :c, :f)"),
                  {"i": oferta_id, "c": campo, "f": fragmento})
    heredar_analisis(s, oferta_id)  # sus repetidas ya agrupadas no pasan por el modelo (RF-14.13)
    borrar_texto_sin_copiar(s, oferta_id)


def alertas_de_hoy(s: Session, usuaria_id: int) -> int:
    """Las ofertas de alertas que le han entrado hoy (hora de Madrid). Solo en modo sistema."""
    return s.execute(text(
        "select count(*) from ofertas where usuaria_id = :u and alerta_portal is not null and "
        "(creada_en at time zone 'Europe/Madrid')::date = (now() at time zone 'Europe/Madrid')::date"),
        {"u": usuaria_id}).scalar_one()


def tiene_alerta(s: Session, usuaria_id: int, portal: str, id_externo: str) -> bool:
    return s.execute(text(
        "select 1 from ofertas where usuaria_id = :u and alerta_portal = :p and id_externo = :i"),
        {"u": usuaria_id, "p": portal, "i": id_externo}).first() is not None


def guardar_alerta(s: Session, usuaria_id: int, c: dict, origenes: list[tuple[str, str]]) -> bool:
    """La oferta de una alerta (spec 011, RF-11.36d): privada de su dueña, «sin texto completo», ya procesada
    y sin sector, familia ni nivel. Si ya la tenía, vuelve a abrirse 30 días. Devuelve si es nueva. Solo en
    modo sistema."""
    fila = s.execute(text(
        "insert into ofertas (usuaria_id, alerta_portal, id_externo, texto_crudo, huella, url, estado, "
        "analisis, procesada_en, sin_texto_completo, fantasma, fraude, titulo, titulo_norm, empresa, "
        "ubicacion, modalidad, remoto, salario_minimo, salario_maximo, salario_moneda, salario_publicado, "
        "salario_rango, salario_anual_eur_min, salario_anual_eur_max, pais, municipio_ine, provincia_ine, "
        "comunidad_ine, huella_blanda, "
        "vigente_hasta) values (:u, :portal, :id_externo, :texto, :huella, :url, 'procesada', "
        "'hecho', now(), true, false, false, :titulo, :titulo_norm, :empresa, :ubicacion, :modalidad, "
        ":remoto, :smin, :smax, :smon, :publicado, :rango, :anual_min, :anual_max, :pais, :municipio, "
        ":provincia, :comunidad, :huella_blanda, now() + interval '30 days') "
        "on conflict (usuaria_id, alerta_portal, id_externo) where alerta_portal is not null do update set "
        "vista_ultima = now(), vigente_hasta = excluded.vigente_hasta, cerrada_en = null, "
        "motivo_cierre = null returning id, (xmax = 0) as nueva"), {"u": usuaria_id, **c}).one()
    if fila.nueva:
        for campo, fragmento in origenes:
            s.execute(text("insert into origen (entidad, entidad_id, campo, fragmento) "
                           "values ('oferta', :i, :c, :f)"), {"i": fila.id, "c": campo, "f": fragmento})
    return fila.nueva


# La del catálogo que es la misma que la de la alerta `a`: por su id en Indeed y LinkedIn (con el dominio de
# su enlace) y, si no, por la huella blanda en 30 días.
_DEL_CATALOGO = ("select c.id from ofertas c where c.usuaria_id is null and c.estado = 'procesada' and "
                 "c.cerrada_en is null and c.repetida_de is null and c.recomendable and ")
_POR_ID = (_DEL_CATALOGO + "a.alerta_portal in ('indeed', 'linkedin') and c.id_externo = a.id_externo and "
           r"c.url ~ ('^https://([a-z0-9-]+\.)?' || a.alerta_portal || '\.com/') order by c.id limit 1")
_POR_HUELLA = (_DEL_CATALOGO + "c.huella_blanda = a.huella_blanda and "
               "c.creada_en > now() - make_interval(days => :d) order by c.id limit 1")


def cruzar_alertas(s: Session) -> int:
    """RF-11.36e2 (D-307): la oferta de una alerta de los últimos 30 días que esté en el catálogo queda
    repetida de ella. Devuelve cuántas. Solo en modo sistema."""
    return s.execute(text(
        "with casa as (select a.id, coalesce((" + _POR_ID + "), (" + _POR_HUELLA + ")) as otra "
        "from ofertas a "
        "where a.alerta_portal is not null and a.repetida_de is null and a.cerrada_en is null "
        "and a.creada_en > now() - make_interval(days => :d)) update ofertas o set repetida_de = casa.otra "
        "from casa where o.id = casa.id and casa.otra is not null"),
        {"d": DIAS_HUELLA_BLANDA}).rowcount


def borrar_texto_sin_copiar(s: Session, oferta_id: int) -> None:
    """RF-14.16b: terminado el análisis de una oferta «sin copiar», se borran su texto y sus fragmentos
    literales; quedan la huella (para ver cambios) y el enlace."""
    texto = s.execute(text("select texto_crudo from ofertas where id=:i and sin_copiar"),
                      {"i": oferta_id}).scalar_one_or_none()
    if texto is None:
        return
    if texto:
        s.execute(text("update ofertas set texto_crudo='', huella_analisis=:a where id=:i"),
                  {"a": huella_analisis(texto), "i": oferta_id})
    s.execute(text("delete from origen where entidad='oferta' and entidad_id=:i and usuaria_id is null"),
              {"i": oferta_id})


def marcar_sin_copiar(s: Session, oferta_id: int) -> None:
    s.execute(text("update ofertas set sin_copiar=true, sin_texto_completo=true where id=:i"),
              {"i": oferta_id})


def devolver_texto(s: Session, fuente_ids: list[int]) -> None:
    """Con un «sí», fuera «sin copiar»: sin huella, la próxima pasada vuelve a entregar el texto."""
    p = {"f": fuente_ids}
    s.execute(text("update ofertas set huella='' where fuente_id = any(:f) and sin_copiar "
                   "and texto_crudo = ''"), p)
    s.execute(text("update ofertas set sin_copiar=false, sin_texto_completo=false "
                   "where fuente_id = any(:f) and sin_copiar"), p)
    s.execute(text("update fuentes set estado_incremental = cast('{}' as jsonb) where id = any(:f)"), p)


def aplicar_sin_copiar(s: Session, fuente_ids: list[int]) -> None:
    """Las ofertas ya guardadas de fuentes que pasan a «sin copiar»: las analizadas pierden el texto ya;
    las que esperan análisis, al analizarse."""
    p = {"f": fuente_ids}
    s.execute(text("update ofertas set sin_copiar=true, sin_texto_completo=true "
                   "where fuente_id = any(:f) and usuaria_id is null and not sin_copiar"), p)
    for oferta_id in s.execute(text(
            "select id from ofertas where fuente_id = any(:f) and sin_copiar and texto_crudo <> '' "
            "and analisis = 'hecho'"), p).scalars().all():
        borrar_texto_sin_copiar(s, oferta_id)


_GRUPOS = {"familias": "familia", "sectores": "sector", "niveles": "nivel", "contratos": "tipo_contrato",
            "jornadas": "jornada",           "paises": "pais"}
_BASE = "from ofertas where estado = 'procesada' and recomendable"


def contadores(s: Session) -> tuple[int, dict[str, dict[str, int]]]:
    """Cuántas ofertas recomendables hay en total y por valor de cada filtro (las casillas)."""
    total = s.execute(text(f"select count(*) {_BASE}")).scalar_one()
    grupos: dict[str, dict[str, int]] = {}
    for grupo, columna in _GRUPOS.items():
        filas = s.execute(text(f"select {columna}, count(*) {_BASE} and {columna} is not null "
                               f"group by {columna}")).all()
        grupos[grupo] = {v: n for v, n in filas}
    filas = s.execute(text(f"select i, count(*) from (select unnest(idiomas_norm) as i {_BASE}) t "
                           "group by i")).all()
    grupos["idiomas"] = {v: n for v, n in filas}
    return total, grupos


def contar_por_puesto(s: Session, titulos: list[str], familia_perfil: str | None = None,
                      sinonimos: dict[str, list[str]] | None = None) -> dict[str, int]:
    """Cuántas ofertas recomendables casan con cada puesto (frase completa del título, RF-9.3d); un
    genérico, solo las de la familia del perfil (RF-12.9)."""
    cuentas = {}
    for t in titulos:
        formas = [n for f in otras_formas(t, (sinonimos or {}).get(t, ())) if (n := normalizar_titulo(f))]
        familia = familia_perfil if es_generico(t) else None
        cuentas[t] = 0 if not formas else s.execute(text(
            f"select count(*) {_BASE} and (' ' || coalesce(titulo_norm, '') || ' ') like any(:p)"
            + (" and (familia is null or familia = :f)" if familia else "")),
            {"p": [f"% {v} %" for n in formas for v in variantes_genero(n)], "f": familia}).scalar_one()
    return cuentas


def titulos_que_contienen(s: Session, q: str, limite: int = 8) -> list[str]:
    """Títulos de ofertas recomendables que contienen lo escrito, los más frecuentes primero.

    Sirve para autocompletar.
    """
    norm = normalizar_titulo(q)
    if not norm:
        return []
    filas = s.execute(text(
        f"select min(titulo) t, count(*) n {_BASE} and titulo is not null "
        "and (' ' || coalesce(titulo_norm, '') || ' ') like :p group by titulo_norm "
        "order by n desc, t limit :l"), {"p": f"%{norm}%", "l": limite}).all()
    return [f[0] for f in filas]


def _url_valida(url: str | None) -> str | None:
    try:
        return str(TypeAdapter(HttpUrl).validate_python(url)) if url else None
    except ValidationError:
        return None


def completas(s: Session, ids: list[int]) -> dict[int, Oferta]:
    """Las ofertas procesadas con ese id, como `Oferta` (para el matcher)."""
    if not ids:
        return {}
    filas = s.execute(text(
        "select id, titulo, empresa, ubicacion, remoto, modalidad, contrato, jornada, salario_minimo, "
        "salario_maximo, salario_moneda, idiomas, requisitos, fecha_publicacion, url, "
        "instrucciones_embebidas, "
        "fantasma, motivos_fantasma, fraude, senales_fraude, dominio_empresa, empresa_validada, "
        "salario_publicado, salario_rango, frase_pedir_salario, sector, familia, nivel, stack, "
        "persona_seleccion from ofertas where estado = 'procesada' and id = any(cast(:ids as int[]))"),
        {"ids": list(ids)}).mappings().all()
    salida: dict[int, Oferta] = {}
    for f in filas:
        salario = None
        if f["salario_minimo"] is not None or f["salario_maximo"] is not None:
            salario = Salario(
                minimo=None if f["salario_minimo"] is None else float(f["salario_minimo"]),
                maximo=None if f["salario_maximo"] is None else float(f["salario_maximo"]),
                moneda=f["salario_moneda"])
        salida[f["id"]] = Oferta(
            titulo=f["titulo"] or "sin título", empresa=f["empresa"], ubicacion=f["ubicacion"],
            remoto=f["remoto"], modalidad=f["modalidad"], contrato=f["contrato"], jornada=f["jornada"],
            salario=salario,
            idiomas=f["idiomas"],
            requisitos=f["requisitos"], persona_seleccion=f["persona_seleccion"],
            fecha_publicacion=f["fecha_publicacion"], url=_url_valida(f["url"]),
            instrucciones_embebidas=f["instrucciones_embebidas"],
            auditoria=Auditoria(
                fantasma=bool(f["fantasma"]), motivos_fantasma=f["motivos_fantasma"],
                fraude=bool(f["fraude"]), senales_fraude=f["senales_fraude"],
                dominio_empresa=f["dominio_empresa"], empresa_validada=f["empresa_validada"],
                salario_publicado=bool(f["salario_publicado"]), salario_rango=f["salario_rango"],
                frase_pedir_salario=f["frase_pedir_salario"]),
            taxonomia=Taxonomia(sector=f["sector"] or "otros", familia=f["familia"] or "otros",
                                nivel=f["nivel"] or "sin_especificar", stack=f["stack"] or []))
    return salida


def frases_de_sueldo(s: Session, ids: list[int]) -> dict[int, str]:
    """La línea del anuncio de la que salió el sueldo (RT-08): dice si es por hora, al mes o al año."""
    filas = s.execute(text(
        "select entidad_id, string_agg(distinct fragmento, ' ') from origen where entidad = 'oferta' "
        "and campo in ('salario_minimo', 'salario_maximo') and entidad_id = any(cast(:ids as int[])) "
        "group by entidad_id"), {"ids": list(ids)}).all()
    return {i: f for i, f in filas}


def dueña(s: Session, oferta_id: int) -> int | None:
    """La usuaria que añadió la oferta, o None si es del catálogo común."""
    return s.execute(text("select usuaria_id from ofertas where id=:i"),
                     {"i": oferta_id}).scalar_one_or_none()


def titulo_y_familia(s: Session, oferta_id: int) -> tuple[str | None, str | None]:
    fila = s.execute(text("select titulo, familia from ofertas where id=:i"), {"i": oferta_id}).first()
    return (fila.titulo, fila.familia) if fila else (None, None)


def hay_propias(s: Session) -> bool:
    """¿La usuaria de la sesión tiene ofertas añadidas ya procesadas? (la RLS deja ver solo las suyas; las de
    alertas se puntúan como las del catálogo, RF-11.36e)"""
    return s.execute(text("select 1 from ofertas where usuaria_id is not null and alerta_portal is null "
                          "and estado = 'procesada' limit 1")).first() is not None


def propias_sin_nota(s: Session, usuaria_id: int, huella: str, limite: int) -> list[int]:
    """Las propias procesadas que aún no tienen nota para esa huella del perfil (RF-10.10c)."""
    return list(s.execute(text(
        "select o.id from ofertas o where o.usuaria_id = :u and o.alerta_portal is null "
        "and o.estado = 'procesada' "
        "and not exists (select 1 from matches m where m.oferta_id = o.id and m.huella_perfil = :h) "
        "and not exists (select 1 from descartes d where d.oferta_id = o.id) "
        "order by o.id limit :l"), {"u": usuaria_id, "h": huella, "l": limite}).scalars())


def marcar_error(s: Session, oferta_id: int, motivo: str) -> None:
    # Si falla un reanálisis, se queda el análisis anterior.
    s.execute(text("update ofertas set estado=case when estado='procesada' then estado else 'error' end, "
                   "motivo_error=:m, analisis='hecho' where id=:i"), {"i": oferta_id, "m": motivo[:500]})
    borrar_texto_sin_copiar(s, oferta_id)


def listar(s: Session, limite: int = 200) -> list[dict]:
    """El catálogo común, de la más nueva a la más antigua."""
    filas = s.execute(text(
        f"select {COLUMNAS_LISTA} from ofertas o left join fuentes f on f.id = o.fuente_id "
        "order by o.id desc limit :l"), {"l": limite}).mappings().all()
    return [dict(f) for f in filas]


def urls_catalogo(s: Session) -> list[tuple[str | None, str | None]]:
    """(dirección, conector de su fuente) de cada oferta del catálogo común (sin las propias)."""
    filas = s.execute(text(
        "select o.url, f.conector from ofertas o left join fuentes f on f.id = o.fuente_id "
        "where o.usuaria_id is null order by o.id")).all()
    return [(u, c) for u, c in filas]


def por_estado(s: Session) -> dict[str, int]:
    return {e: n for e, n in s.execute(text(
        "select estado, count(*) from ofertas group by estado order by estado")).all()}


def errores_recientes(s: Session, n: int = 10) -> list[dict]:
    filas = s.execute(text(
        "select o.id, o.titulo, o.motivo_error, f.nombre as fuente, o.creada_en from ofertas o "
        "left join fuentes f on f.id = o.fuente_id where o.estado='error' and o.usuaria_id is null "
        "order by o.id desc limit :n"), {"n": n}).mappings().all()
    return [dict(f) for f in filas]


def propias(s: Session, usuaria_id: int, limite: int = 10) -> list[dict]:
    """Las ofertas añadidas por la usuaria, de la más nueva a la más antigua."""
    filas = s.execute(text(
        f"select {COLUMNAS_LISTA} from ofertas o left join fuentes f on f.id = o.fuente_id "
        "where o.usuaria_id = :u and o.alerta_portal is null order by o.id desc limit :l"),
        {"u": usuaria_id, "l": limite}).mappings().all()
    return [dict(f) for f in filas]


def progreso_de_analisis(s: Session, ids: list[int]) -> dict[int, int]:
    """El avance de la última tarea `procesar_oferta` de cada oferta (sesión de sistema)."""
    if not ids:
        return {}
    filas = s.execute(text(
        "select distinct on (entidad_id) entidad_id, estado, progreso from tareas "
        "where tipo = 'procesar_oferta' and entidad_id = any(cast(:ids as int[])) "
        "order by entidad_id, id desc"), {"ids": list(ids)}).all()
    return {e: (100 if estado == "hecha" else p) for e, estado, p in filas}


def original(s: Session, oferta_id: int) -> dict | None:
    """El texto completo y su origen; la URL solo si es http(s) (RF-8.3b)."""
    f = s.execute(text(
        f"select o.titulo, o.empresa, o.atribucion, {COLUMNAS_ALERTA}, "
        "o.fecha_publicacion, o.url, case when o.sin_copiar then '' else o.texto_crudo end as texto, "
        "f.nombre as fuente, o.sin_texto_completo, o.sin_copiar, o.empleo_publico "
        "from ofertas o left join fuentes f on f.id = o.fuente_id where o.id = :i"),
        {"i": oferta_id}).mappings().first()
    if f is None:
        return None
    url = f["url"] if f["url"] and f["url"].lower().startswith(("http://", "https://")) else None
    return {"titulo": f["titulo"], "empresa": f["empresa"], "atribucion": f["atribucion"],
            "fuente": f["fuente"], "propia": f["propia"], "alerta_portal": f["alerta_portal"],
            "resumen_de_alerta": f["resumen_de_alerta"], "fecha_publicacion": f["fecha_publicacion"],
            "url": url, "texto": f["texto"], "sin_texto_completo": f["sin_texto_completo"],
            "sin_copiar": f["sin_copiar"],
            "empleo_publico": f["empleo_publico"]}


def visible(s: Session, oferta_id: int) -> bool:
    """¿La oferta existe y la usuaria de la sesión puede verla? (RLS: catálogo o propia)"""
    return s.execute(text("select 1 from ofertas where id = :i"), {"i": oferta_id}).first() is not None


def propias_sin_tarea(s: Session) -> list[tuple[int, int]]:
    """(oferta, usuaria) de las ofertas propias guardadas sin presupuesto: pendientes y sin ninguna tarea
    de análisis (RF-10.9e). Solo en modo sistema."""
    filas = s.execute(text(
        "select o.id, o.usuaria_id from ofertas o where o.usuaria_id is not null and o.estado = 'pendiente' "
        "and not exists (select 1 from tareas t where t.tipo = 'procesar_oferta' and t.entidad_id = o.id) "
        "order by o.id")).all()
    return [(f[0], f[1]) for f in filas]


def ids_recomendables_comunes(s: Session, limite: int) -> list[int]:
    """Las ofertas recomendables y ya procesadas del catálogo común, las más recientes primero."""
    return [f[0] for f in s.execute(text(
        "select id from ofertas where estado = 'procesada' and recomendable "
        "and usuaria_id is null order by fecha_publicacion desc nulls last, id desc limit :n"),
        {"n": limite})]
