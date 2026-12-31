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

En Bar Sol llevé la sala y la barra de 2021 a 2026, con arqueo de caja al cierre.

Manejo el TPV y tengo un inglés B1. He formado a dos compañeros nuevos.

Me gustaría seguir aprendiendo el oficio con vosotros.

Un saludo"""

# «De dónde sale cada línea»: cada cita, literal del CV.
TPV = "Manejo de TPV y arqueo de caja al cierre."
TRAZA_CV = [{"frase": f, "fragmento": f} for f in (
    "Atención de una sala de 14 mesas y de la barra.", TPV, "Formación de dos compañeros nuevos.",
    "Preparación de desayunos para 80 personas.", "Certificado de manipulador de alimentos, 2024")]
TRAZA_CARTA = [
    {"frase": "En Bar Sol llevé la sala y la barra de 2021 a 2026, con arqueo de caja al cierre.",
     "fragmento": "Bar Sol, 2021-2026",
     "fragmentos": ["Bar Sol, 2021-2026", "Atención de una sala de 14 mesas y de la barra.", TPV]},
    {"frase": "Manejo el TPV y tengo un inglés B1.", "fragmento": TPV, "fragmentos": [TPV, "inglés (B1)"]},
    {"frase": "He formado a dos compañeros nuevos.", "fragmento": "Formación de dos compañeros nuevos."},
]

# puesto, empresa, lugar, jornada, nota, texto de la oferta, explicación, requisitos (texto, tipo, cubierto)
OFERTAS = [
    ("Camarero de sala y barra", "Grupo La Plaza", "Sevilla", "completa", 88,
     "Buscamos camarero para sala y barra. Imprescindible manejo de TPV. Se valora inglés.",
     "Tu experiencia en sala y barra encaja con lo que piden.\nEl inglés que acreditas es B1.",
     [("Manejo de TPV", "exigido", "si"), ("Inglés", "valorable", "si")]),
    ("Camarero de desayunos", "Hotel Azahar", "Sevilla", "parcial", 76,
     "Turno de mañana en el comedor del hotel. Experiencia en desayunos.",
     "Has preparado desayunos para 80 personas.\nSería en sala y no en cocina.",
     [("Experiencia en desayunos", "exigido", "si")]),
    ("Camarero de eventos", "Salones Ribera", "Dos Hermanas", "parcial", 64,
     "Servicio en bodas y congresos. Fines de semana. Se pide carné de conducir.",
     "Tienes la experiencia de sala.\nPiden carné de conducir y no aparece en tu perfil.",
     [("Experiencia en sala", "exigido", "si"), ("Carné de conducir", "exigido", "no")]),
    ("Jefe de rango", "Restaurante La Dársena", "Sevilla", "completa", 52,
     "Responsable de rango con 4 años de experiencia e inglés B2.",
     "Has formado a compañeros, pero no has llevado un rango.\nPiden más inglés del que acreditas.",
     [("4 años de experiencia como responsable de rango", "exigido", "no"), ("Inglés B2", "exigido", "no")]),
    # Sin candidatura: en ellas se ve «Preparar candidatura». La última sale la primera en «Más recientes».
    ("Barista", "Café del Puente", "Sevilla", "parcial", 58,
     "Cafetería de especialidad. Se valora experiencia preparando café.",
     "Tienes experiencia en barra.\nNo aparece formación de barista en tu perfil.",
     [("Experiencia preparando café", "valorable", "a_medias")]),
    ("Camarero de terraza", "Bar Luna", "Sevilla", "completa", 82,
     "Terraza de 20 mesas en temporada de verano. Manejo de TPV.",
     "Has llevado una sala de 14 mesas y la barra, con TPV.",
     [("Manejo de TPV", "exigido", "si")]),
]

PREGUNTAS = [
    "Cuéntame una vez en que algo salió mal en un turno de mucho trabajo y qué hiciste para arreglarlo.",
    "¿Cómo enseñaste el trabajo a un compañero nuevo?",
    "¿De qué parte de tu trabajo en Bar Sol estás más satisfecho?",
]



def cita_de_oferta(texto: str) -> str:
    """«De la oferta», en «De dónde sale»: su última frase, literal."""
    return texto.rstrip(".").split(". ")[-1]


def perfil(version: int) -> dict:
    origen = {"fuente": "cv", "cv_id": 1, "fragmento": "Camarero de sala y barra · Bar Sol"}
    return {
        "version": version,
        "taxonomia": {"sector": "hosteleria_turismo", "familia": "hosteleria_restauracion",
                      "nivel": "junior", "stack": []},
        "experiencias": [
            {"puesto": "Camarero de sala y barra", "empresa": "Bar Sol", "origen": origen,
             "descripcion": "Sala de 14 mesas y barra, TPV y arqueo de caja. Formé a dos compañeros."},
            {"puesto": "Ayudante de cocina", "empresa": "Hotel Mirador", "origen": origen,
             "descripcion": "Desayunos para 80 personas."}],
        "idiomas": [{"idioma": "es", "nivel": "nativo", "origen": origen},
                    {"idioma": "en", "nivel": "B1", "origen": origen}],
        "preguntas_pendientes": [{"campo": "idiomas", "motivo": "ambiguo",
                                  "pregunta": "¿Puedes atender una mesa en inglés?"}],
    }


def sembrar() -> str:
    """Escribe los datos en la base desechable y devuelve la cookie de la sesión."""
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
        datos = Perfil.model_validate(perfil(version))
        perfiles.guardar_perfil(s, u, pid, datos, "# Alex Ejemplo\n\n" + CV)
        perfiles.guardar_preferencias(s, u, Preferencias(puestos=["Camarero de sala y barra", "Camarero"]))

        ofertas = []
        with sesion_sistema(motor) as sis:
            for i, (titulo, empresa, lugar, jornada, _, descripcion, _, pide) in enumerate(OFERTAS, 1):
                ofertas.append(sis.execute(text(
                    "insert into ofertas (texto_crudo, estado, titulo, titulo_norm, empresa, ubicacion, "
                    "pais, jornada, familia, nivel, fantasma, fraude, url, requisitos) "
                    "values (:x, 'procesada', :t, 'camarero', :e, :l, 'ES', :j, "
                    "'hosteleria_restauracion', 'junior', false, false, :url, "
                    "cast(:r as jsonb)) returning id"),
                    {"x": descripcion, "t": titulo, "e": empresa, "l": lugar, "j": jornada,
                     "url": f"https://ejemplo.test/ofertas/{i}",
                     "r": json.dumps([r for r, _, _ in pide])}).scalar_one())
        matches.guardar(s, u, version, [
            {"oferta_id": o, "nota": OFERTAS[i][4], "condiciones": "medio", "explicacion": OFERTAS[i][6],
             "cita_perfil": "Sala de 14 mesas y barra, TPV y arqueo de caja",
             "cita_oferta": cita_de_oferta(OFERTAS[i][5]), "retirada": False,
             "nota_modelo": OFERTAS[i][4], "relacion": "mismo_puesto",
             "marcas": [{"requisito": n, "tipo": tipo, "cubierto": cubierto}
                        for n, (_, tipo, cubierto) in enumerate(OFERTAS[i][7], 1)]}
            for i, o in enumerate(ofertas)])

        # Candidaturas en cuatro momentos: para revisar, aprobada, enviada y con entrevista.
        estados = ("borrador", "aprobada", "enviada", "entrevista")
        for i, estado in enumerate(estados):
            s.execute(text(
                "insert into candidaturas (usuaria_id, oferta_id, perfil_version, preparacion, estado, "
                "cv_contenido, carta_contenido, cv_traza, carta_traza) "
                "values (:u, :o, :v, 'lista', :e, :c, :k, cast(:tc as jsonb), cast(:tk as jsonb))"),
                {"u": u, "o": ofertas[i], "v": version, "e": estado, "c": CV,
                 "k": CARTA.format(empresa=OFERTAS[i][1]),
                 "tc": json.dumps(TRAZA_CV), "tk": json.dumps(TRAZA_CARTA)})
        # El pase las cuenta: sin esto, «0 de 20» con cuatro candidaturas hechas.
        s.execute(text("insert into consumo (usuaria_id, periodo_desde, del_pase) "
                       "select :u, desde, :n from pases where usuaria_id = :u"), {"u": u, "n": len(estados)})

        preguntas = [{"n": n, "texto": t, "parte": 1, "tipos": [], "clave": f"catalogo:{n}",
                      "origen": "catalogo"} for n, t in enumerate(PREGUNTAS, 1)]
        entrevista.crear_entrevista(s, u, "inicial", 1, {"preguntas": preguntas})
        entrevista.guardar_respuesta(
            s, u, origen="entrevista", clave="catalogo:1", catalogo=1, pregunta=PREGUNTAS[0],
            normalizada=PREGUNTAS[0].lower(), prefiere_no=False,
            respuesta="Un sábado faltó un compañero. Repartí las mesas con la encargada "
                      "y avisé a cada una de la espera.")
    return u


if __name__ == "__main__":
    sesion = {"usuaria_id": sembrar(), "csrf": "demo"}
    datos = base64.b64encode(json.dumps(sesion).encode())
    print(TimestampSigner(os.environ["SESSION_SECRET"]).sign(datos).decode())
