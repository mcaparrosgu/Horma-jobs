"""Fixtures de base de datos: Postgres de Compose, base `<POSTGRES_DB>_test`."""
import os
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from horma.config import ajustes

RAIZ = Path(__file__).resolve().parent.parent

# El Compose de producción exige HORMA_VERSION (el SHA publicado, spec 018): los tests usan una cualquiera.
os.environ.setdefault("HORMA_VERSION", "prueba")

# Entrada cerrada de fábrica (spec 015, RF-15.1); los tests la usan abierta, con datos inventados de la
# responsable. `tests/test_s15_entrada.py` prueba la cerrada.
for _k, _v in {"HORMA_ENTRADA": "abierta", "HORMA_RESPONSABLE_NOMBRE": "Responsable Inventada",
               "HORMA_RESPONSABLE_NIF": "00000000T", "HORMA_RESPONSABLE_DOMICILIO": "Calle Falsa 1, Sevilla",
               "HORMA_RESPONSABLE_CORREO": "responsable@ejemplo.test"}.items():
    os.environ.setdefault(_k, _v)

# El `.env` de quien ejecuta no enciende el navegador del envío (spec 011, F): las pruebas ponen su clave.
os.environ.setdefault("HORMA_CLAVE_ENVIO", "")


def _url_test(url: str) -> str:
    u = make_url(url)
    return u.set(database=f"{u.database}_test").render_as_string(hide_password=False)


def _urls() -> tuple[str, str]:
    a = ajustes()
    migracion = os.environ.get("DATABASE_URL_MIGRACIONES")
    if not (a.database_url and migracion):
        from dotenv import dotenv_values

        migracion = dotenv_values(RAIZ / ".env").get("DATABASE_URL_MIGRACIONES", "")
    return _url_test(a.database_url), _url_test(migracion)


@pytest.fixture(scope="session")
def urls_bd():
    app, mig = _urls()
    try:
        e = create_engine(mig)
        with e.connect() as c:
            c.execute(text("select 1"))
        e.dispose()
    except Exception as exc:  # sin Postgres: se salta en local, falla en CI
        if os.environ.get("CI"):
            raise
        pytest.skip(f"Postgres no disponible (docker compose up -d postgres): {exc}")
    return app, mig


@pytest.fixture(scope="session")
def bd_migrada(urls_bd):
    """Esquema limpio y migrado con el rol propietario."""
    from alembic import command
    from alembic.config import Config

    app, mig = urls_bd
    e = create_engine(mig, isolation_level="AUTOCOMMIT")
    with e.connect() as c:
        c.execute(text("DROP SCHEMA public CASCADE"))
        c.execute(text("CREATE SCHEMA public AUTHORIZATION horma_migrador"))
        c.execute(text("GRANT USAGE ON SCHEMA public TO horma_app"))
    e.dispose()
    cfg = Config(str(RAIZ / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", mig)
    command.upgrade(cfg, "head")
    return urls_bd


@pytest.fixture
def motor_app(bd_migrada):
    e = create_engine(bd_migrada[0])
    yield e
    e.dispose()


@pytest.fixture
def motor_migrador(bd_migrada):
    e = create_engine(bd_migrada[1])
    yield e
    e.dispose()


@pytest.fixture(autouse=False)
def bd_limpia(request, motor_migrador):
    """Tablas vacías y la semilla de fuentes recién sembrada."""
    from horma.web.semilla import sembrar_fuentes

    with motor_migrador.begin() as c:
        c.execute(text("TRUNCATE origen, ofertas, tareas, llm_llamadas, usuarias, fuentes, "
                       "calificaciones_fuente, ejecuciones_ingesta, claves_api, cv_archivos, perfiles, "
                       "preferencias, cv_base, matches, candidaturas, candidatura_eventos, "
                       "cv_base_versiones, alertas, checkpoints, checkpoint_blobs, checkpoint_writes, "
                       "exclusiones_ingesta, informes_vigia, portales_envio, codigos_pase "
                       "RESTART IDENTITY CASCADE"))
        c.execute(text("update ajustes_sistema set valor = fabrica"))
        sembrar_fuentes(c)
        c.execute(text(PLANES_DE_FABRICA))
        c.execute(text("DROP TRIGGER IF EXISTS prueba_pase ON usuarias"))
        if "sin_pase_de_prueba" not in request.fixturenames:
            c.execute(text(PASE_DE_PRUEBA))


# 017: con el gratuito no hay candidaturas ni puntuar solo; cada usuaria nueva de los tests entra con un pase
# en vigor. Los que prueban el gratuito piden `sin_pase_de_prueba`.
PLANES_DE_FABRICA = (
    "update planes set (candidaturas_periodo, tope_periodo_usd, tope_dia_usd, tope_dia_paquete_usd, "
    "puntuar_dia_usd) = (select f.candidaturas_periodo, f.tope_periodo_usd, f.tope_dia_usd, "
    "f.tope_dia_paquete_usd, f.puntuar_dia_usd from jsonb_populate_record(null::planes, fabrica) f)")
PASE_DE_PRUEBA = """
CREATE OR REPLACE FUNCTION prueba_dar_pase() RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER
SET search_path = public AS $$ BEGIN
    IF to_regclass('public.pases') IS NULL THEN RETURN NEW; END IF;   -- un test ha bajado la migración
    INSERT INTO pases (usuaria_id, desde, hasta, origen)
        VALUES (NEW.id, now() - interval '1 minute', now() + interval '30 days', 'codigo');
    RETURN NEW;
END $$;
CREATE TRIGGER prueba_pase AFTER INSERT ON usuarias FOR EACH ROW EXECUTE FUNCTION prueba_dar_pase();
"""


@pytest.fixture
def tope_dia(motor_migrador):
    """Cambia el tope del día de los dos planes (spec 017), como la administradora en Admin."""
    def poner(usd: float) -> None:
        with motor_migrador.begin() as c:
            c.execute(text("update planes set tope_dia_usd = :v, tope_dia_paquete_usd = :v"), {"v": usd})

    return poner


@pytest.fixture
def sin_pase_de_prueba():
    """Marca de los tests de la 017 que necesitan usuarias en el gratuito."""


@pytest.fixture(autouse=True)
def _sin_peticiones_a_la_oferta(request, monkeypatch):
    """Antes de redactar se pide la URL de la oferta (spec 014, RF-14.21): en los tests, sin red."""
    if "sigue_abierta" not in request.node.nodeid:
        from horma.tools import sigue_abierta

        monkeypatch.setattr(sigue_abierta, "motivo_cierre", lambda url, **kw: None)


@pytest.fixture(autouse=True)
def _ingesta_sin_lotes_salvo_que_se_pida(request, monkeypatch):
    """Con lotes (spec 014), una oferta de fuente no crea tarea; los tests anteriores cuentan con ella."""
    from horma import config

    if not request.node.get_closest_marker("lotes"):
        monkeypatch.setenv("HORMA_INGESTA_LOTES", "false")
    config.ajustes.cache_clear()
    yield
    config.ajustes.cache_clear()


@pytest.fixture
def estilo_real():
    """Marca de los tests de la fase 5 (T24-T26) que comprueban el análisis de estilo automático."""


@pytest.fixture(autouse=True)
def _sin_analisis_de_estilo_salvo_que_se_pida(request, monkeypatch):
    """Perfilar o subir una carta encola `analizar_estilo` (fase 5, RF-5.6d); los tests antiguos cuentan
    las tareas y no lo esperan. Los que sí lo comprueban piden `estilo_real`."""
    if "estilo_real" in request.fixturenames:
        return
    from horma.web.services import estilo as servicio

    monkeypatch.setattr(servicio, "encolar_si_no_hay_guia", lambda s, usuaria_id: None)


@pytest.fixture
def oferta_un_agente():
    """Marca de los tests que usan `analizador-oferta` (S5, RF-10.10): una sola llamada por oferta."""


@pytest.fixture(autouse=True)
def _oferta_con_tres_llamadas_salvo_que_se_pida(request, monkeypatch):
    """Los tests antiguos de `procesar_oferta` simulan tres respuestas (extractor, auditor, clasificador).
    El ajuste vale `true` por defecto en producción; aquí se pone a `false` salvo que el test pida
    `oferta_un_agente`. La caché de ajustes se limpia al empezar y al acabar."""
    if "oferta_un_agente" not in request.fixturenames:
        monkeypatch.setenv("HORMA_OFERTA_UN_AGENTE", "false")
    ajustes.cache_clear()
    yield
    ajustes.cache_clear()


@pytest.fixture
def limites_reales():
    """Marca de los tests de la fase 5 (T20-T23) que comprueban de verdad el mínimo y el máximo."""


@pytest.fixture(autouse=True)
def _sin_limite_de_palabras_salvo_que_se_pida(request, monkeypatch):
    """Los CV de los tests antiguos son de una o dos líneas: `validar_cv` (fase 5, RF-5.4) no les cuenta las
    palabras. Los tests que sí las cuentan piden `limites_reales`."""
    if "limites_reales" in request.fixturenames:
        return
    from horma.tools import validar_cv as modulo

    monkeypatch.setattr(modulo, "CV_PALABRAS_MIN", 0)
    monkeypatch.setattr(modulo, "CV_PALABRAS_MAX", 10**9)


@pytest.fixture
def juez_automatico(monkeypatch):
    """Los tests de la fase 2 y 5 del CV base no cuentan con la llamada al juez que suma RF-5.4d: la
    aprueba sola cuando la cola de respuestas simuladas está vacía o la siguiente es del generador, y no
    la apunta en `llamadas`. Si la cola trae una respuesta del juez, se usa esa."""
    from horma.llm.simulado import ProveedorSimulado

    original = ProveedorSimulado.generar
    aprobado = {"veredicto_cv": "aprobado", "veredicto_carta": "aprobado", "problemas": []}

    def generar(self, *, modelo, sistema, usuario, esquema, timeout):
        siguiente = self._respuestas[0] if self._respuestas else None
        auto = "revisor de candidaturas" in sistema and (
            siguiente is None or (isinstance(siguiente, dict) and "contenido" in siguiente))
        if auto:
            self._respuestas.insert(0, aprobado)
        r = original(self, modelo=modelo, sistema=sistema, usuario=usuario, esquema=esquema, timeout=timeout)
        if auto:
            self.llamadas.pop()
        return r

    monkeypatch.setattr(ProveedorSimulado, "generar", generar)


@pytest.fixture(autouse=True)
def _sin_red_en_la_ingesta(request, monkeypatch):
    """RF-14.7: los tests de la spec 014 no salen del equipo (RT-15 a RT-19, job `calidad`)."""
    if not request.node.path.name.startswith("test_s14_"):
        return
    import socket

    conectar = socket.socket.connect

    def solo_local(s, destino):
        if isinstance(destino, tuple) and destino[0] not in ("127.0.0.1", "::1", "localhost"):
            raise RuntimeError(f"un test de ingesta intentó salir a la red: {destino}")
        return conectar(s, destino)

    monkeypatch.setattr(socket.socket, "connect", solo_local)


@pytest.fixture
def nombre_exigido():
    """Marca de los tests de la spec 015 (T04) que comprueban que sin nombre no se sube ningún CV."""


@pytest.fixture(autouse=True)
def _sin_exigir_nombre_salvo_que_se_pida(request, monkeypatch):
    """Subir un CV exige su nombre (RF-15.2); los tests antiguos suben sin él. Los que lo comprueban piden
    `nombre_exigido`."""
    if "nombre_exigido" in request.fixturenames:
        return
    from horma.web.services import cv as servicio

    monkeypatch.setattr(servicio, "exigir_nombre", lambda engine, usuaria_id, tu_nombre=None: None)
