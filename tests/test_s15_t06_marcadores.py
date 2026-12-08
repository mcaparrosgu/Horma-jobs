# ruff: noqa: E501 - nombres de test largos
"""Spec 015 · T06 (RF-15.4): la puerta única tapa con marcadores el nombre y el contacto antes de llamar al modelo
y los repone en la salida."""
import json

import pytest
from pydantic import BaseModel

from horma.llm import contexto, gateway
from horma.llm.marcadores import reponer, tapar
from horma.llm.simulado import ProveedorSimulado

DATOS = {"nombre": "Lucía Fernández Gómez"}


def test_tapa_el_nombre_en_sus_formas_y_no_el_de_pila_suelto():
    texto = ("LUCIA FERNANDEZ es camarera. Fernández trabajó en el Bar Sol. "
             "Contacto: lucía fernández gómez. Lucía vive en Madrid.")
    tapado, mapa = tapar(texto, DATOS)
    for fuera in ("LUCIA", "FERNANDEZ", "Fernández", "gómez", "fernández"):
        assert fuera not in tapado
    assert "Lucía vive en Madrid" in tapado   # el nombre de pila, solo, no se tapa
    assert reponer(tapado, mapa) == texto


def test_el_nombre_de_pila_va_tapado_junto_a_un_apellido_y_en_orden_inverso():
    tapado, mapa = tapar("Fernández Gómez, Lucía\nLucía Gómez", DATOS)
    assert "Lucía" not in tapado and "Gómez" not in tapado
    assert reponer(tapado, mapa) == "Fernández Gómez, Lucía\nLucía Gómez"


def test_un_nombre_de_una_sola_palabra_se_tapa_entero():
    tapado, _ = tapar("Hola Marta, bienvenida", {"nombre": "Marta"})
    assert "Marta" not in tapado


def test_las_particulas_y_las_palabras_cortas_del_nombre_no_se_tapan():
    datos = {"nombre": "María del Carmen San José"}
    tapado, _ = tapar("Atención en la terraza del hotel y las mesas de San Juan", datos)
    assert tapado == "Atención en la terraza del hotel y las mesas de San Juan"


def test_tapa_correos_telefonos_enlaces_y_direccion_y_no_la_ciudad():
    texto = ("Escríbeme a lucia.f@correo.es o al +34 612 34 56 78, 612345678, 961 23 45 67 o +34 961234567. "
             "Web: https://lucia.dev/cv, www.lucia.es y linkedin.com/in/lucia. Vivo en C/ Mayor 12, 3.º B, Madrid.")
    tapado, mapa = tapar(texto, {})
    for fuera in ("correo.es", "612", "961", "lucia.dev", "www.", "linkedin.com", "Mayor", "3.º B"):
        assert fuera not in tapado, fuera
    assert "Madrid" in tapado
    assert reponer(tapado, mapa) == texto


def test_no_confunde_con_telefonos_fechas_ni_cifras():
    texto = "Camarera 2019-2023, 5 años de experiencia, salario 1.200 € y 30 horas en el Bar Sol (ASP.NET)."
    assert tapar(texto, {}) == (texto, {})


def test_los_marcadores_son_estables_dentro_de_una_llamada():
    tapado, mapa = tapar("a@x.es b@y.es a@x.es", {})
    assert tapado.split() == ["[CORREO_1]", "[CORREO_2]", "[CORREO_1]"]
    assert mapa == {"[CORREO_1]": "a@x.es", "[CORREO_2]": "b@y.es"}


def test_repone_en_textos_dentro_de_objetos_y_deja_los_marcadores_desconocidos():
    _, mapa = tapar("a@x.es", {})
    objeto = {"cita": "mi correo [CORREO_1]", "lista": ["[CORREO_1]", "[CORREO_9]"], "n": 3}
    assert reponer(objeto, mapa) == {"cita": "mi correo a@x.es", "lista": ["a@x.es", "[CORREO_9]"], "n": 3}


# --- En la puerta única ---
class Entrada(BaseModel):
    cv: str


class Salida(BaseModel):
    resumen: str
    cita: str


CV = "Lucía Fernández Gómez\nCamarera en el Bar Sol\nlucia.f@correo.es · +34 612 34 56 78"


def _pasar(respuesta, datos):
    prov = ProveedorSimulado([respuesta])
    with contexto.de_usuaria(datos):
        r = gateway.completar(agente="prueba", prompt="Eres un agente.", entrada=Entrada(cv=CV),
                              esquema_salida=Salida, proveedor=prov)
    return r, prov


def test_el_modelo_no_recibe_nada_y_la_salida_vuelve_repuesta_y_valida():
    r, prov = _pasar({"resumen": "[NOMBRE_1] es camarera; escribe a [CORREO_1]", "cita": "[CORREO_1] · [TELEFONO_1]"},
                     {"nombre": "Lucía Fernández Gómez"})
    enviado = prov.llamadas[0]["usuario"]
    for fuera in ("Lucía", "Fernández", "lucia.f", "612"):
        assert fuera not in enviado
    assert json.loads(enviado)["cv"].splitlines()[1] == "Camarera en el Bar Sol"
    assert r.resumen == "Lucía Fernández Gómez es camarera; escribe a lucia.f@correo.es"
    assert r.cita in CV   # la cita casa con el CV original (RT-08)


def test_sin_usuaria_en_contexto_solo_tapa_los_patrones():
    prov = ProveedorSimulado([{"resumen": "x", "cita": "y"}])
    gateway.completar(agente="prueba", prompt="Eres un agente.", entrada=Entrada(cv=CV),
                      esquema_salida=Salida, proveedor=prov)
    enviado = json.loads(prov.llamadas[0]["usuario"])["cv"]
    assert "Lucía Fernández Gómez" in enviado and "correo.es" not in enviado and "612" not in enviado


def test_sin_nada_que_tapar_la_peticion_no_cambia():
    entrada = Entrada(cv="Camarera en el Bar Sol")
    prov = ProveedorSimulado([{"resumen": "x", "cita": "y"}])
    with contexto.de_usuaria(DATOS):
        gateway.completar(agente="prueba", prompt="Eres un agente.", entrada=entrada,
                          esquema_salida=Salida, proveedor=prov)
    assert prov.llamadas[0]["usuario"] == entrada.model_dump_json()


def test_las_senales_de_manipulacion_se_miran_con_el_texto_ya_tapado(monkeypatch):
    vistas = []
    from horma.llm import vigilancia

    original = vigilancia.senales_entrada
    monkeypatch.setattr(vigilancia, "senales_entrada", lambda t: vistas.append(t) or original(t))
    _pasar({"resumen": "x", "cita": "y"}, DATOS)
    assert vistas and all("lucia.f@correo.es" not in v for v in vistas)


def test_el_contexto_se_quita_al_salir():
    with contexto.de_usuaria(DATOS):
        assert contexto.actuales() == DATOS
    assert contexto.actuales() is None
    with pytest.raises(RuntimeError):
        with contexto.de_usuaria(DATOS):
            raise RuntimeError
    assert contexto.actuales() is None


# --- En el worker (base real) ---
@pytest.mark.bd
@pytest.mark.usefixtures("juez_automatico")
def test_el_worker_pone_a_la_usuaria_en_contexto_y_el_perfil_guarda_las_citas_originales(motor_app, bd_limpia):
    from sqlalchemy import text

    from horma.web.db import sesion_de, sesion_sin_usuaria
    from horma.web.queue import worker
    from horma.web.repositories import perfiles, tareas

    with sesion_sin_usuaria(motor_app) as s:
        u = s.execute(text("select obtener_o_crear_usuaria('google-A')")).scalar_one()
    cv_texto = "Lucía Fernández Gómez\nlucia.f@correo.es · +34 612 34 56 78\nCamarera en Bar Sol, 2020-2023"
    with sesion_de(motor_app, u) as s:
        s.execute(text("update usuarias set contacto = cast(:c as jsonb) where id = :u"),
                  {"c": json.dumps({"nombre": "Lucía Fernández Gómez"}), "u": u})
        cv_id = s.execute(text(
            "insert into cv_archivos (usuaria_id, nombre, nombre_original, ruta, tipo, clase, tamano, texto) "
            "values (:u, 'CV', 'cv.md', gen_random_uuid()::text, 'md', 'fuente', 10, :t) returning id"),
            {"u": u, "t": cv_texto}).scalar_one()
        pid, _ = perfiles.nueva_version(s, u)
        tareas.encolar(s, u, "perfilar", pid, 1.0, 3)
    extraccion = {"perfil": {"experiencias": [{
        "puesto": "Camarera", "empresa": "Bar Sol", "inicio": "2020", "fin": "2023",
        "origen": {"fuente": "cv", "cv_id": cv_id, "fragmento": "Camarera en Bar Sol, 2020-2023"}}],
        "habilidades": [{"nombre": "Atención al público", "origen": {
            "fuente": "cv", "cv_id": cv_id, "fragmento": "[CORREO_1] · [TELEFONO_1]"}}]}}
    tax = {"sector": "hosteleria_turismo", "familia": "hosteleria_restauracion", "nivel": "junior", "stack": []}
    prov = ProveedorSimulado([extraccion, tax])
    assert worker.procesar_una(motor_app, prov) in ("hecha", "error")
    pedidas = " ".join(x["usuario"] for x in prov.llamadas)
    for fuera in ("Lucía", "Fernández", "lucia.f", "612 34"):
        assert fuera not in pedidas
    with sesion_de(motor_app, u) as s:
        fila = s.execute(text("select estado, datos from perfiles where id = :i"), {"i": pid}).one()
    assert fila.estado == "hecha", fila
    assert fila.datos["habilidades"][0]["origen"]["fragmento"] == "lucia.f@correo.es · +34 612 34 56 78"
