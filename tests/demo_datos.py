"""Los datos inventados de la demo pública (spec 021, RF-21.65). Corre dentro del contenedor `api` de la base
desechable que levanta `demo.js`; no llama al modelo. Imprime la cookie de la sesión."""
import base64
import json
import os

from itsdangerous import TimestampSigner
from sqlalchemy import create_engine, text

from horma.config import ajustes
from horma.schemas.perfil import Perfil
from horma.schemas.preferencias import Preferencias
from horma.web import legal
from horma.web.db import sesion_de, sesion_sin_usuaria, sesion_sistema
from horma.web.repositories import entrevista, matches, perfiles

CV = """## Experiencia
**Camarero de sala y barra** · Bar Sol, 2021-2026
- Atención de una sala de 14 mesas y de la barra.
- Manejo de TPV y arqueo de caja al cierre.
- Formación de dos compañeros nuevos.

**Ayudante de cocina** · Hotel Mirador, 2019-2021
- Preparación de desayunos para 80 personas.

## Formación
Certificado de manipulador de alimentos, 2024

## Idiomas
Español (nativo), inglés (B1)"""

CARTA = """Hola, equipo de {empresa}:

En Bar Sol llevo desde 2021 la sala y la barra, con arqueo de caja al cierre. Es el trabajo que \
describe vuestra oferta.

He formado a dos compañeros nuevos. No tengo experiencia en eventos de más de 100 personas.

Me gustaría aprender a organizar servicios grandes con vosotros.

Un saludo"""

# puesto, empresa, lugar, jornada, nota, texto de la oferta, explicación
OFERTAS = [
    ("Camarero de sala y barra", "Grupo La Plaza", "Sevilla", "completa", 88,
     "Buscamos camarero para sala y barra. Imprescindible manejo de TPV. Se valora inglés.",
     "Tu experiencia en sala y barra encaja con lo que piden.\nEl inglés que acreditas es B1."),
    ("Camarero de desayunos", "Hotel Azahar", "Sevilla", "parcial", 76,
     "Turno de mañana en el comedor del hotel. Experiencia en desayunos.",
     "Has preparado desayunos para 80 personas.\nSería en sala y no en cocina."),
    ("Camarero de eventos", "Salones Ribera", "Dos Hermanas", "parcial", 64,
     "Servicio en bodas y congresos. Fines de semana. Se pide carné de conducir.",
     "Tienes la experiencia de sala.\nPiden carné de conducir y no aparece en tu perfil."),
    ("Jefe de rango", "Restaurante La Dársena", "Sevilla", "completa", 52,
     "Responsable de rango con 4 años de experiencia y buen nivel de inglés.",
     "Has formado a compañeros, pero no has llevado un rango.\nPiden más inglés del que acreditas."),
    # Sin candidatura: en ellas se ve «Preparar candidatura».
    ("Camarero de terraza", "Bar Luna", "Sevilla", "completa", 82,
     "Terraza de 20 mesas en temporada de verano. Manejo de TPV.",
     "Has llevado una sala de 14 mesas y la barra, con TPV."),
    ("Barista", "Café del Puente", "Sevilla", "parcial", 58,
     "Cafetería de especialidad. Se valora experiencia preparando café.",
     "Tienes experiencia en barra.\nNo aparece formación de barista en tu perfil."),
]

PREGUNTAS = [
    "Cuéntame una vez en que algo salió mal en un turno de mucho trabajo y qué hiciste para arreglarlo.",
    "¿Cómo enseñaste el trabajo a un compañero nuevo?",
    "¿De qué parte de tu trabajo en Bar Sol estás más satisfecho?",
]

motor = create_engine(os.environ["DATABASE_URL"])
with sesion_sin_usuaria(motor) as s:
    u = s.execute(text("select obtener_o_crear_usuaria('demo')")).scalar_one()

with sesion_sistema(motor) as s:   # un pase inventado: la demo enseña Horma entera
    s.execute(text("insert into pases (usuaria_id, desde, hasta, origen) values "
                   "(:u, '2026-12-01', '2027-12-31', 'codigo')"), {"u": u})

with sesion_de(motor, u) as s:
    s.execute(text("select ver_politica(cast(:u as integer), cast(:v as text))"),
              {"u": u, "v": legal.POLITICA["version"]})
    s.execute(text("select ver_condiciones(cast(:u as integer), cast(:v as text))"),
              {"u": u, "v": legal.condiciones(ajustes().cobro_para(False))["version"]})
    s.execute(text("update usuarias set contacto = cast(:c as jsonb) where id = :u"),
              {"c": json.dumps({"nombre": "Alex Ejemplo", "correo": "alex@ejemplo.test"}), "u": u})
    pid, version = perfiles.nueva_version(s, u)
    origen = {"fuente": "cv", "cv_id": 1, "fragmento": "Camarero de sala y barra · Bar Sol"}
    perfil = Perfil.model_validate({
        "version": version,
        "taxonomia": {"sector": "hosteleria_turismo", "familia": "hosteleria_restauracion",
                      "nivel": "junior", "stack": []},
        "experiencias": [
            {"puesto": "Camarero de sala y barra", "empresa": "Bar Sol", "origen": origen,
             "descripcion": "Sala de 14 mesas y barra, TPV y arqueo de caja. Formé a dos compañeros."},
            {"puesto": "Ayudante de cocina", "empresa": "Hotel Mirador", "origen": origen,
             "descripcion": "Desayunos para 80 personas."}],
        "preguntas_pendientes": [{"campo": "idiomas", "motivo": "ambiguo",
                                  "pregunta": "¿Puedes atender una mesa en inglés?"}],
    })
    perfiles.guardar_perfil(s, u, pid, perfil, "# Alex Ejemplo\n\n" + CV)
    perfiles.guardar_preferencias(s, u, Preferencias(puestos=["Camarero de sala y barra", "Camarero"]))

    ofertas = []
    with sesion_sistema(motor) as sis:
        for i, (titulo, empresa, lugar, jornada, _, descripcion, _) in enumerate(OFERTAS, 1):
            ofertas.append(sis.execute(text(
                "insert into ofertas (texto_crudo, estado, titulo, titulo_norm, empresa, ubicacion, pais, "
                "jornada, familia, nivel, fantasma, fraude, url, requisitos) values (:x, 'procesada', :t, "
                "'camarero', :e, :l, 'ES', :j, 'hosteleria_restauracion', 'junior', false, false, :url, "
                "cast(:r as jsonb)) returning id"),
                {"x": descripcion, "t": titulo, "e": empresa, "l": lugar, "j": jornada,
                 "url": f"https://ejemplo.test/ofertas/{i}",
                 "r": json.dumps(["Experiencia en sala", "Inglés B2"])}).scalar_one())
    marcas = [{"requisito": 1, "tipo": "exigido", "cubierto": "si"},
              {"requisito": 2, "tipo": "valorable", "cubierto": "a_medias"}]
    matches.guardar(s, u, version, [
        {"oferta_id": o, "nota": OFERTAS[i][4], "condiciones": "medio", "explicacion": OFERTAS[i][6],
         "cita_perfil": "Camarero de sala y barra", "cita_oferta": "camarero", "retirada": False,
         "nota_modelo": OFERTAS[i][4], "marcas": marcas, "relacion": "mismo_puesto"}
        for i, o in enumerate(ofertas)])

    # Candidaturas en cuatro momentos: para revisar, aprobada, enviada y con entrevista.
    for i, estado in enumerate(("borrador", "aprobada", "enviada", "entrevista")):
        s.execute(text(
            "insert into candidaturas (usuaria_id, oferta_id, perfil_version, preparacion, estado, "
            "cv_contenido, carta_contenido, cv_traza, carta_traza) "
            "values (:u, :o, :v, 'lista', :e, :c, :k, '[]', '[]')"),
            {"u": u, "o": ofertas[i], "v": version, "e": estado, "c": CV,
             "k": CARTA.format(empresa=OFERTAS[i][1])})

    preguntas = [{"n": n, "texto": t, "parte": 1, "tipos": [], "clave": f"catalogo:{n}", "origen": "catalogo"}
                 for n, t in enumerate(PREGUNTAS, 1)]
    entrevista.crear_entrevista(s, u, "inicial", 1, {"preguntas": preguntas})
    entrevista.guardar_respuesta(
        s, u, origen="entrevista", clave="catalogo:1", catalogo=1, pregunta=PREGUNTAS[0],
        normalizada=PREGUNTAS[0].lower(), prefiere_no=False,
        respuesta="Un sábado faltó un compañero. Repartí las mesas con la encargada "
                  "y avisé a cada una de la espera.")

sesion = {"usuaria_id": u, "csrf": "demo"}
datos = base64.b64encode(json.dumps(sesion).encode())
print(TimestampSigner(os.environ["SESSION_SECRET"]).sign(datos).decode())
