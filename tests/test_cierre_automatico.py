from datetime import date

import cierre_automatico as ca


def previo(ultimo, provisional=False, revisar=None, anio=2026):
    return {"anio": anio, "ultimo_mes_cerrado": ultimo,
            "estado": {"provisional": provisional, "revisar_desde": revisar}}


def test_cierra_el_mes_pasado_si_falta():
    accion, mes, _ = ca.decidir(date(2026, 12, 1), previo(10))
    assert (accion, mes) == ("cerrar", 11)


def test_confirma_cuando_llega_la_fecha_de_revision():
    p = previo(11, provisional=True, revisar="2026-12-04")
    assert ca.decidir(date(2026, 12, 3), p)[0] == "nada"
    assert ca.decidir(date(2026, 12, 4), p)[0] == "confirmar"


def test_no_hace_nada_si_esta_al_dia():
    assert ca.decidir(date(2026, 12, 10), previo(11))[0] == "nada"


def test_enero_no_cierra_diciembre_solo_avisa():
    """Riesgo conocido del cambio de año: el cierre de diciembre es manual."""
    accion, mes, _ = ca.decidir(date(2027, 1, 5), previo(12))
    assert (accion, mes) == ("aviso", None)


def test_cambio_de_anio_sin_cierres_previos_cierra_desde_cero():
    accion, mes, _ = ca.decidir(date(2027, 2, 2), previo(12, anio=2026))
    assert (accion, mes) == ("cerrar", 1)
