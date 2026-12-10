"""La candidatura de ejemplo (spec 017, RF-17.16c): se genera una vez con el flujo real sobre una persona y
una oferta inventadas, se revisa a mano y se guarda en `static/ejemplo/candidatura.json`. Sin base de datos.
Cuesta dinero (~0,2 USD): `UV_NO_SYNC=1 uv run python scripts/ejemplo_candidatura.py`, con
`ANTHROPIC_API_KEY` en `.env`."""
import json
from pathlib import Path

from horma.flows.candidatura import crear
from horma.llm import metricas
from horma.schemas.oferta import Auditoria, Oferta
from horma.schemas.taxonomia import Taxonomia

DESTINO = Path(__file__).resolve().parent.parent / "horma" / "web" / "static" / "ejemplo" / "candidatura.json"
TOPE_USD = 0.30

# Todo inventado: ni la persona, ni el bar, ni las empresas existen.
CV_MAESTRO = """# CV

## Perfil
Camarera de sala con cinco años en bares y cafeterías. Turnos de mañana y de fin de semana.

## Experiencia
### Camarera de sala · Cafetería El Mirador de Ejemplo · 03/2022 - 06/2026
- Atención de una terraza de 18 mesas en turnos de mañana.
- Cobro con TPV y cierre de caja al terminar el turno.
- Formación de tres compañeras nuevas en la comanda y el servicio de mesa.

### Ayudante de camarera · Bar La Acequia Inventada · 05/2021 - 02/2022
- Montaje y recogida de sala.
- Preparación de cafés y desayunos en barra.

## Formación
- Certificado de manipulador de alimentos, 2021.
- Bachillerato, 2020.

## Idiomas
- Español: nativo.
- Inglés: B1.
"""

OFERTA = Oferta(
    titulo="Camarera de sala", empresa="Bar La Plazuela Inventada", ubicacion="Zaragoza",
    modalidad="presencial", contrato="indefinido, jornada completa",
    idiomas=["inglés básico"],
    requisitos=["experiencia en sala", "manejo de TPV y cierre de caja", "carné de manipulador de alimentos",
                "experiencia con cócteles"],
    auditoria=Auditoria(fantasma=False, fraude=False, salario_publicado=False),
    taxonomia=Taxonomia(sector="hosteleria_turismo", familia="hosteleria_restauracion", nivel="intermedio",
                        stack=["tpv"]))


def main() -> None:
    estado = {"usuaria_id": 0, "perfil_version": 1, "oferta": OFERTA.model_dump(mode="json"),
              "cv_maestro": CV_MAESTRO, "otros_resumenes": [], "cvs_base": [], "longitud_cv": None,
              "sin_carta_pedida": False, "informacion_usuaria": None, "respuestas_entrevista": None,
              "guia_estilo": None}
    with metricas.capturar(tope=TOPE_USD) as llamadas:
        try:
            r = crear().run(estado)
        finally:
            coste = sum(ll.coste for ll in llamadas)
            print(f"{len(llamadas)} llamadas, {coste:.4f} USD")
    ejemplo = {
        "estado": "borrador", "preparacion": r["preparacion"],
        "oferta": {"id": None, "titulo": OFERTA.titulo, "empresa": OFERTA.empresa},
        "cv_contenido": r["cv_contenido"], "cv_traza": r["cv_traza"],
        "carta_contenido": r["carta_contenido"], "carta_traza": r["carta_traza"],
        "huecos": r["huecos"], "avisos": r["avisos"]}
    DESTINO.parent.mkdir(parents=True, exist_ok=True)
    DESTINO.write_text(json.dumps(ejemplo, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Guardado en {DESTINO}. Revísalo a mano antes de subirlo.")


if __name__ == "__main__":
    main()
