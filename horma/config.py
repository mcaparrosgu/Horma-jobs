"""Configuración desde .env (nunca secretos en el código)."""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Ajustes(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "development"
    log_level: str = "info"
    # Errores a Sentry (UE, sin datos personales; spec 018, RF-18.20). Vacío: no se envía nada.
    sentry_dsn: str = ""
    anthropic_api_key: str = ""
    # Modelo real por tamaño de modelo (ajustables por entorno)
    modelo_pequeno: str = "claude-haiku-5-5"
    modelo_mayor: str = "claude-sonnet-5-5"
    # Precio en USD por millón de tokens (entrada, salida): tarifa oficial de Anthropic consultada el
    # 21-nov-2026 (platform.claude.com/docs/en/about-claude/pricing). Haiku 5.5: tramo de hasta 100K tokens
    # por petición (0,50 / 2,50 por encima); nuestras peticiones son siempre más cortas.
    precio_pequeno: tuple[float, float] = (0.10, 0.50)
    precio_mayor: tuple[float, float] = (2.0, 10.0)
    llm_timeout_s: float = 240.0  # una tanda con marcas por requisito pasa de 60 s (spec 012, D-126)
    llm_reintentos: int = 3

    database_url: str = ""
    google_client_id: str = ""
    google_client_secret: str = ""
    google_redirect_uri: str = "http://localhost:8000/auth/google/callback"
    session_secret: str = ""
    tope_coste_tarea: float = 0.50
    tope_reintentos_tarea: int = 3

    # Fase 1
    horma_admins: str = ""  # identificadores `sub` de Google separados por comas
    # Entrada (spec 015, RF-15.1): cerrada hasta el paso 9. Solo entran las admins y los correos verificados
    # de la lista de pruebas. Abrirla exige `abierta` y los datos de la responsable (RF-15.21).
    horma_entrada: str = "cerrada"
    horma_avisame: bool = False  # «Avísame» en la portada (spec 021, RF-21.48)
    horma_envio_modo: str = "prueba"  # «real» solo en la parte 3 de la spec 011 (RF-11.16)
    horma_cobro_modo: str = "apagado"  # «prueba» (solo administradores) o «real» (spec 019, RF-19.1)
    stripe_clave_secreta: str = ""
    stripe_secreto_aviso: str = ""  # el que firma los avisos de Stripe
    stripe_iva: str = ""  # id del tipo de IVA del 21 % incluido (scripts/stripe_preparar.py)
    horma_correos_prueba: str = ""  # RT-20: en modo prueba, solo se escribe a estas (con comas)
    horma_portal_prueba: str = "normal"  # variante del portal de mentira (RF-11.16)
    tope_coste_envio: float = 0.05  # USD: responder un formulario (modelo pequeño)
    # Spec 011, G2: apagado hasta que la política lo diga y pase el eval `respuestas` (T38).
    horma_leer_respuestas: bool = False
    tope_coste_etiqueta: float = 0.02  # USD: etiquetar un correo (modelo pequeño)
    horma_dominio_correo: str = "hormajobs.com"  # el de la dirección de Horma de cada usuaria (D-180)
    horma_buzon: str = ""  # «local» (carpeta de `.eml`, pruebas) o «ses»; vacío, sin buzón
    horma_buzon_carpeta: str = ""
    aws_region: str = "eu-west-1"  # Irlanda (D-180)
    aws_access_key_id: str = ""
    aws_secret_access_key: str = ""
    horma_s3_correo: str = ""  # el cubo donde SES deja lo recibido
    horma_sns_tema: str = ""  # ARN del tema que avisa: solo se aceptan sus avisos
    limite_copias_hora: int = 30  # copias por dirección y hora
    limite_alertas_dia: int = 200  # ofertas nuevas de alertas por usuario y día (RF-11.36h)
    buzon_callado_dias: int = 7
    # Cifra los datos de un envío (RF-11.9). Se genera una vez y no se cambia: sin ella no se leen.
    horma_clave_datos: str = ""
    horma_cuentas_prueba: str = ""  # correos verificados de Google separados por comas
    horma_responsable_nombre: str = ""
    horma_responsable_nif: str = ""
    horma_responsable_domicilio: str = ""
    horma_responsable_correo: str = ""
    limite_ofertas_por_minuto: int = 60  # por clave de API
    # Ingestor y consola: hablan con la API, nunca con la base de datos (RF-1.2)
    horma_api_url: str = "http://127.0.0.1:8000"
    horma_clave_ingesta: str = ""
    horma_clave_envio: str = ""  # alcance «envio»: la del navegador del envío (spec 011, bloque F)

    # Fase 2: archivos de CV (volumen solo de la API) y topes de coste por tipo de tarea (USD)
    ruta_archivos: str = "data/archivos"
    max_cv_bytes: int = 5 * 1024 * 1024
    tope_coste_perfilar: float = 0.50
    tope_coste_recomendar: float = 1.00
    tope_coste_puntuar_lote: float = 1.00  # spec 017, T23: lo estimado de un lote de una usuaria
    tope_coste_puntuar_propias: float = 1.00  # fase 5: las ofertas que la usuaria añade
    tope_coste_estilo: float = 0.50  # fase 5: la guía de estilo (una llamada)
    tope_coste_entrevista: float = 0.20  # spec 016: preparar las preguntas (una llamada al modelo pequeño)
    tope_coste_sugerencia: float = 0.05  # spec 016: una respuesta sugerida (una llamada al modelo pequeño)
    tope_coste_puntuacion: float = 0.05  # spec 016: los signos de un dictado (una llamada al modelo pequeño)

    # Spec 018 (RF-18.5): conexiones del grupo del `worker` (0 = las de siempre). Con varios `worker`
    # a la vez, la suma debe quedar por debajo de las 100 de Postgres.
    db_conexiones: int = 0

    # Lector de URL (spec 014, bloque J): Apify, de respaldo; sin token, solo las capas propias (RF-5.3j)
    apify_token: str = ""
    vigia_candidatas: bool = False  # T46: calificaciones con modelo (hasta 0,30 USD al día), con el OK de Mar
    apify_timeout_s: float = 60.0
    limite_url_hora: int = 10

    # Fase 8 · puntuar sin botón (RF-8.5)
    intervalo_recomendar_min: int = 60  # entre dos puntuaciones al abrir Recomendadas
    tope_coste_puntuar_una: float = 0.05  # USD por oferta suelta

    # Fase 3: topes de construcción (USD); el de uso real se fija al medir el coste, antes de usuarias
    tope_coste_releer: float = 0.20  # «Volver a leer» (D-314): lector y juez sobre el texto editado
    tope_coste_candidatura: float = 1.00

    # Fase 4 · Límites de ritmo por minuto (RF-4.6d): login por IP; CV y candidaturas por usuaria
    limite_login_por_minuto: int = 20
    limite_cv_por_minuto: int = 10
    limite_candidaturas_por_minuto: int = 10
    limite_codigos_por_minuto: int = 5   # canjes de código de pase (spec 017)
    limite_compras_por_minuto: int = 5   # compras creadas (spec 019)

    # RF-14.18: las ofertas de una fuente se analizan por lotes y dentro del tope diario.
    horma_ingesta_lotes: bool = True
    # Spec 017, bloque X: puntuar por lotes a las usuarias y barrer a diario los lotes sin anotar. Apagado de
    # fábrica hasta T27.
    lotes_usuarias: bool = False

    # Fase 4 · Alertas (RF-4.7b). Sin `SMTP_HOST` solo hay pantalla y log.
    alerta_gasto_dia_usd: float = 5.0
    alerta_tasa_errores: float = 0.5  # fracción de llamadas con resultado distinto de «ok», última hora
    alerta_min_llamadas: int = 10  # mínimo de llamadas en la última hora para evaluar la tasa
    alerta_intervalo_min: int = 5  # cada cuántos minutos comprueba el worker
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_usuario: str = ""
    smtp_password: str = ""
    alertas_correo: str = ""
    horma_dominio: str = ""  # para el enlace a /costes del correo

    def cuentas_prueba(self) -> set[str]:
        return {s.strip().lower() for s in self.horma_cuentas_prueba.split(",") if s.strip()}

    def entrada_abierta(self) -> bool:
        """`HORMA_ENTRADA=abierta` y los cuatro datos de la responsable rellenos (RF-15.1)."""
        datos = (self.horma_responsable_nombre, self.horma_responsable_nif,
                 self.horma_responsable_domicilio, self.horma_responsable_correo)
        return self.horma_entrada.strip().lower() == "abierta" and all(d.strip() for d in datos)

    def cobro_para(self, es_admin: bool) -> bool:
        """Si el cobro está encendido para quien pregunta (RF-19.1); cualquier otro valor es «apagado»."""
        modo = self.horma_cobro_modo.strip().lower()
        return modo == "real" or (modo == "prueba" and es_admin)

    def admins(self) -> set[str]:
        return {s.strip() for s in self.horma_admins.split(",") if s.strip()}


@lru_cache
def ajustes() -> Ajustes:
    return Ajustes()
