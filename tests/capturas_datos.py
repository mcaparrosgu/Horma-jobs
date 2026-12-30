"""Datos inventados para `tests/capturas.js`. Corre dentro del contenedor `api`; no llama al modelo.
Imprime «id cookie candidatura ruta_del_pdf». Los textos son largos a propósito, para ver si desbordan."""
import base64
import hashlib
import json
import os
import tempfile

from fpdf import FPDF
from itsdangerous import TimestampSigner
from sqlalchemy import create_engine, text

from horma.config import ajustes
from horma.llm.metricas import Llamada
from horma.schemas.perfil import Perfil
from horma.schemas.preferencias import Preferencias
from horma.tools.buscar_ofertas import buscar_ofertas
from horma.web import cifrado, entidades, legal
from horma.web.buzon.local import Local
from horma.web.db import sesion_de, sesion_sin_usuaria, sesion_sistema
from horma.web.repositories import cv, matches, perfiles, tareas, trazas
from horma.web.services import cuenta
from horma.web.services.correo import procesar_correo
from horma.web.services.cv import carpeta

CV = "## Experiencia\nCamarera de sala y barra en Bar Sol, 2020-2023\nManejo de TPV y arqueo de caja"
# Un voluntariado con el nombre puesto y otro sin él (spec 015, RF-15.48).
CV += "\n## Otras actividades\nVoluntaria en una entidad social (1), 2019-2021, reparto de alimentos"
CARTA = "Hola equipo,\nTrabajé en Bar Sol desde 2020 atendiendo sala y barra.\nUn saludo"

motor = create_engine(os.environ["DATABASE_URL"])
with sesion_sin_usuaria(motor) as s:
    u = s.execute(text("select obtener_o_crear_usuaria('prueba-capturas')")).scalar_one()

pdf = FPDF()
for hoja in (1, 2):
    pdf.add_page()
    pdf.set_font("Helvetica", size=22)
    pdf.cell(0, 12, f"Ana Prueba - Curriculum (hoja {hoja})", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", size=12)
    pdf.multi_cell(0, 7, "Camarera de sala y barra en Bar Sol, 2020-2023. Manejo de TPV.\n" * 8)
carpeta().mkdir(parents=True, exist_ok=True)
fichero = carpeta() / f"capturas-{u}.pdf"
original = bytes(pdf.output())
cifrado_, clave_envuelta = cifrado.cifrar_archivo(original)  # como si hubiera pedido guardarlo
fichero.write_bytes(cifrado_)

with sesion_de(motor, u) as s:
    # Con la política sin ver, todas las pantallas llevarían a /politica-nueva (RF-15.22).
    s.execute(text("select ver_politica(cast(:u as integer), cast(:v as text))"),
              {"u": u, "v": legal.POLITICA["version"]})
    s.execute(text("select ver_condiciones(cast(:u as integer), cast(:v as text))"),   # igual (RF-19.22)
              {"u": u, "v": legal.condiciones(ajustes().cobro_para(True))["version"]})
    cv_id = cv.crear(s, u, nombre="Currículum de hostelería y atención al público 2026",
                     nombre_original="curriculum-ana-prueba-hosteleria-2026.pdf", ruta=fichero.name,
                     tipo="pdf", clase="fuente", tamano=len(original), texto=CV,
                     huella=hashlib.sha256(original).hexdigest(), escrito_por_ella=False)
    cv.poner_clave(s, cv_id, clave_envuelta)
    pid, version = perfiles.nueva_version(s, u)
    origen = {"fuente": "cv", "cv_id": cv_id, "fragmento": "Camarera de sala y barra en Bar Sol"}
    perfil = {
        "version": version,
        "taxonomia": {"sector": "hosteleria_turismo", "familia": "hosteleria_restauracion",
                      "nivel": "junior", "stack": []},
        "experiencias": [{"puesto": "Camarera de sala y barra", "empresa": "Restaurante Bar Sol de la Plaza",
                          "descripcion": "Atendía sala y barra y hacía el arqueo de caja.",
                          "origen": origen}],
        "actividades": [{"descripcion": d, "inicio": "2019", "fin": "2021", "origen": origen}
                        for d in ("Voluntaria en una entidad social (1), reparto de alimentos",
                                  "Voluntaria en una entidad social, acompañamiento a personas mayores")],
        "preguntas_pendientes": [{"campo": "idiomas", "motivo": "ambiguo",
                                  "pregunta": "¿Qué nivel de inglés tienes?"}],
    }
    perfiles.guardar_perfil(s, u, pid, Perfil.model_validate(perfil), "# Ana Prueba\n\n" + CV)
    perfiles.guardar_preferencias(s, u, Preferencias(
        puestos=["Camarera de sala y barra", "Camarera"],
        sinonimos={"Camarera de sala y barra": ["Waitress", "Mesera"]},
        puestos_sugeridos=[
            {"titulo": "Camarera de sala y barra", "dato": "Camarera de sala y barra", "nivel": 1,
             "tipo_dato": "puesto", "marcado": True},
            {"titulo": "Responsable de atención al cliente en establecimientos de restauración",
             "dato": "Grado Superior en Dirección de Servicios de Restauración", "tipo_dato": "titulacion"}]))
    # Solo ofertas que pasan «Qué buscas»; con otras, la pantalla saldría vacía.
    ofertas = matches.ids_candidatas(s, buscar_ofertas(perfiles.preferencias(s)))[:6]
    if not ofertas:   # ninguna casa: cuatro inventadas en el catálogo (el borrado las quita)
        with sesion_sistema(motor) as sis:
            ofertas = [sis.execute(text(
                "insert into ofertas (texto_crudo, estado, titulo, titulo_norm, empresa, familia, nivel, "
                "fantasma, fraude, url) values ('captura-inventada', 'procesada', :t, 'camarera', :e, "
                "'hosteleria_restauracion', 'junior', false, false, "
                "'https://ejemplo.teamtailor.com/jobs/1') returning id"),
                {"t": titulo, "e": empresa}).scalar_one()
                for titulo, empresa in (
                    ("Camarera de sala y barra para temporada de verano", "Grupo Restaurador La Plaza Mayor"),
                    ("Camarera de eventos", "Salones Sol"), ("Camarera", "Bar Luna"),
                    ("Camarera de desayunos", "Hotel Mirador"))]
    with sesion_sistema(motor) as sis:   # RF-14.43: que una fuente del panel enseñe sus datos y su origen
        sis.execute(text(
            "update ofertas set fuente_id=(select id from fuentes where nombre='arbeitnow'), "
            "jornada='parcial', de_fuente='{jornada}' "
            "where texto_crudo='captura-inventada' and usuaria_id is null"))
    # Spec 012, bloque R: una oferta que añadió ella de otro puesto («No está en lo que buscas») y requisitos
    # con marcas, para «También pide…» (RF-12.40); las notas llegan por debajo de 50 («Por qué no te la
    # recomendamos», RF-12.41).
    with sesion_sistema(motor) as propia:
        ofertas.append(propia.execute(text(
            "insert into ofertas (usuaria_id, texto_crudo, estado, titulo, titulo_norm, empresa, familia, "
            "nivel, fantasma, fraude) values (:u, 'captura-inventada', 'procesada', 'Contable de empresa', "
            "'contable de empresa', 'Gestoría Norte', 'finanzas_contabilidad', 'junior', false, false) "
            "returning id"), {"u": u}).scalar_one())
    with sesion_sistema(motor) as sis:
        sis.execute(text("update ofertas set requisitos = cast(:r as jsonb) "
                         "where id = any(cast(:i as int[]))"),
                    {"r": json.dumps(["3 años de experiencia en sala", "Carné de conducir", "Inglés B2",
                                 "Certificado de discapacidad"]),
                     "i": ofertas})
    marcas = [{"requisito": 1, "tipo": "exigido", "cubierto": "a_medias"},
              {"requisito": 2, "tipo": "exigido", "cubierto": "no"},
              {"requisito": 3, "tipo": "exigido", "cubierto": "no"}]
    matches.guardar(s, u, version, [
        {"oferta_id": o, "nota": 88 - 14 * i, "condiciones": "medio",
         "explicacion": "Tu experiencia en sala encaja con lo que piden.\nFalta acreditar el inglés.",
         "cita_perfil": "Camarera de sala y barra", "cita_oferta": "camarera", "retirada": False,
         "nota_modelo": 88 - 14 * i, "marcas": marcas, "relacion": "mismo_puesto"}
        for i, o in enumerate(ofertas)])
    candidatura = 0
    for oferta in ofertas[:4]:
        candidatura = s.execute(text(
            "insert into candidaturas (usuaria_id, oferta_id, perfil_version, preparacion, cv_contenido,"
            " carta_contenido, cv_traza, carta_traza) values (:u, :o, :v, 'lista', :c, :k, '[]', '[]')"
            " returning id"), {"u": u, "o": oferta, "v": version, "c": CV, "k": CARTA}).scalar_one()

# Spec 017, bloque Y (RF-17.56): la traza inventada de la última candidatura de la cuenta de prueba (que es
# administradora): cuatro llamadas con textos largos, una con pensamiento y otra con un `<script>` de mentira.
LARGO = ("Camarera de sala y barra en Restaurante Bar Sol de la Plaza, con atención al público en terraza "
         "y salón. ") * 6
LLAMADAS = (
    ("redactor-cv", "mayor", 4210, 1380, 640, 0.0412, 8400, {"contenido": LARGO, "traza": []}),
    ("redactor-carta", "mayor", 3980, 910, 380, 0.0301, 6100, {"carta": LARGO}),
    ("lector-ia", "pequeno", 820, 120, None, 0.0006, 900, {"criterios": []}),
    ("juez-candidatura", "mayor", 5300, 260, None, 0.0188, 3200,
     {"veredicto_cv": "aprobado", "veredicto_carta": "aprobado", "problemas": ["<script>alert(1)</script>"]}))
with sesion_de(motor, u) as s:
    for agente, modelo, t_in, t_out, pensado, coste, ms, salida in LLAMADAS:
        tareas.registrar_llamadas(s, None, [Llamada(agente, modelo, t_in, t_out, coste, ms, "ok",
                                                     tokens_pensamiento=pensado)])
        entrada = json.dumps({"cv_maestro": "# [NOMBRE_1]\n" + LARGO,
                              "contacto": "[CORREO_1] · [TELEFONO_1]"}, ensure_ascii=False)
        trazas.guardar(s, u, candidatura, entrada, json.dumps(salida, ensure_ascii=False))

# «Horma envía por ti» (011): correo, el envío encendido con filtros antiguos (sale la pregunta) y un permiso.
with sesion_de(motor, u) as s:
    s.execute(text("update usuarias set contacto = cast(:c as jsonb) where id = :u"),
              {"c": json.dumps({"nombre": "Ana Prueba", "correo": "ana.prueba.correo.largo@ejemplo.test"}),
               "u": u})
    entidades.guardar(s, u, "1", "Parroquia San Juan Bautista de la Santísima Trinidad")
    s.execute(text("insert into envio_usuaria (usuaria_id, activo, permiso_trabajo) "
                   "values (:u, true, cast(:p as jsonb)) on conflict (usuaria_id) do nothing"),
              {"u": u, "p": json.dumps({"ES": {"puedo": True, "patrocinio": False}})})
    s.execute(text("insert into direcciones_horma (usuaria_id, parte_local) values (:u, :d) "
                   "on conflict (usuaria_id) do nothing"), {"u": u, "d": f"ana.prueba.{u}"})

    # «Pendientes de ti» (T23): un envío parado con una pregunta, una casilla y un dato.
    if candidatura:
        pausas = [
            {"campo": "a", "etiqueta": "¿Tienes disponibilidad para trabajar los fines de semana y festivos?",
             "motivo": "pregunta", "tipo": "seleccion", "opciones": ["Sí", "No"], "enlace": None},
            {"campo": "b", "etiqueta": "Consiento que guarden mi CV para futuras ofertas",
             "motivo": "consentimiento", "tipo": "casilla", "opciones": [], "enlace": None},
            {"campo": "c", "etiqueta": "Nacionalidad", "motivo": "dato", "tipo": "texto", "opciones": [],
             "enlace": None}]
        s.execute(text("insert into envios (usuaria_id, candidatura_id, origen, estado, pendientes) "
                       "values (:u, :c, 'por_mi', 'pendiente_de_ti', cast(:p as jsonb))"),
                  {"u": u, "c": candidatura, "p": json.dumps(pausas)})

        # El registro (T29): uno enviado de prueba y otro que le toca a ella.
        respuestas = [
            {"campo": "nombre", "etiqueta": "Nombre y apellidos *", "valor": "Ana Prueba",
             "origen": "contacto"},
            {"campo": "correo", "etiqueta": "Correo electrónico *", "origen": "direccion",
             "valor": "ana.prueba.con.una.direccion.muy.larga@ejemplo.test"},
            {"campo": "telefono", "etiqueta": "Teléfono", "valor": None, "origen": None},
            {"campo": "nacionalidad", "etiqueta": "Nacionalidad *", "valor": None, "origen": "datos"}]
        otras = s.execute(text("select id from candidaturas where id <> :c order by id"),
                          {"c": candidatura}).scalars().all()
        for cid, estado, motivo in zip(otras, ("enviada", "enviala_tu", "en_tanda"),
                                       (None, "El portal pide un captcha: este envío lo haces tú.", None),
                                       strict=False):
            s.execute(text(
                "insert into envios (usuaria_id, candidatura_id, origen, estado, motivo, respuestas, "
                "captura, "
                "enlace_politica, enviado_en) values (:u, :c, 'por_mi', :e, :m, cast(:r as jsonb), :cap, "
                "'/_portal-prueba/politica', now())"),
                {"u": u, "c": cid, "e": estado, "m": motivo, "cap": b"<p>Gracias</p>",
                 "r": json.dumps(respuestas)})

# Un correo de la empresa que casa con el envío de prueba, por el mismo camino que uno de verdad (bloque G).
correo = ("From: Seleccion <rrhh@grupo-plaza.example>\n"
          f"To: ana.prueba.{u}@{ajustes().horma_dominio_correo}\n"
          "Subject: Tu candidatura en Grupo Restaurador La Plaza Mayor\n\n"
          "Hemos recibido tu candidatura.\n").encode()
with tempfile.TemporaryDirectory() as carpeta_buzon:
    procesar_correo(motor, Local(carpeta_buzon), "captura.eml", correo)

# «Horma envía por ti» (bloque H): con el consentimiento sale el bloque; un portal en pausa, para Admin.
cuenta.dar_consentimiento(motor, u, "envio", legal.VERSION_ENVIO, "captura")
with sesion_sistema(motor) as sis:
    sis.execute(text("insert into portales_envio (portal, en_pausa, comprobado_en, ultimo_fallo) "
                     "values ('mentira', true, now(), 'captura: el formulario ha cambiado: cv') "
                     "on conflict (portal) do nothing"))

sesion = {"usuaria_id": u, "csrf": "prueba"}
datos = base64.b64encode(json.dumps(sesion).encode())
print(u, TimestampSigner(os.environ["SESSION_SECRET"]).sign(datos).decode(), candidatura, fichero)
