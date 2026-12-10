"""Spec 011, bloque H, T41: cuándo toca preparar, avisar y lanzar la tanda (RF-11.21 y 11.21b)."""
from datetime import UTC, date, datetime, time

from horma.tools.horario_tanda import local, proxima, toca_hoy, vispera

LABORABLES = [1, 2, 3, 4, 5]
HORA = time(8, 30)


def en_madrid(dia: int, hora: int, minuto: int = 0) -> datetime:
    """Diciembre de 2026 (UTC+1): el 11 es viernes y el 14, lunes."""
    return local(datetime(2026, 12, dia, hora - 1, minuto, tzinfo=UTC), "Europe/Madrid")


def test_la_tanda_toca_a_su_hora_y_solo_en_sus_dias():
    assert toca_hoy(en_madrid(11, 8, 29), HORA, LABORABLES) is None
    assert toca_hoy(en_madrid(11, 8, 30), HORA, LABORABLES) == date(2026, 12, 11)
    assert toca_hoy(en_madrid(12, 9), HORA, LABORABLES) is None   # sábado


def test_apagado_a_su_hora_sale_al_encenderse_ese_dia():
    assert toca_hoy(en_madrid(11, 19), HORA, LABORABLES) == date(2026, 12, 11)


def test_lo_del_fin_de_semana_va_al_lunes():
    assert proxima(en_madrid(12, 11), LABORABLES, lanzada_hoy=False) == date(2026, 12, 14)
    assert proxima(en_madrid(11, 7), LABORABLES, lanzada_hoy=False) == date(2026, 12, 11)
    assert proxima(en_madrid(11, 9), LABORABLES, lanzada_hoy=True) == date(2026, 12, 14)


def test_la_vispera_es_el_dia_antes_desde_su_hora():
    assert vispera(en_madrid(13, 17), LABORABLES, desde=time(18)) is None
    assert vispera(en_madrid(13, 18), LABORABLES, desde=time(18)) == date(2026, 12, 14)   # domingo
    assert vispera(en_madrid(11, 20), LABORABLES, desde=time(18)) is None   # mañana es sábado


def test_sin_dias_no_hay_tanda():
    assert proxima(en_madrid(11, 9), [], lanzada_hoy=False) is None
