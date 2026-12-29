from datetime import datetime, timedelta, timezone

import vigilar_estado as v

AHORA = datetime(2026, 12, 3, 18, 37, tzinfo=timezone.utc)


def estado_hace(horas):
    return {"actualizado": (AHORA - timedelta(hours=horas)).astimezone(timezone(timedelta(hours=-5))).isoformat()}


def test_edad_horas_con_zona_horaria_de_lima():
    assert v.edad_horas(estado_hace(3), AHORA) == 3


def test_edad_invalida_o_ausente_es_none():
    assert v.edad_horas({}, AHORA) is None
    assert v.edad_horas({"actualizado": "no es fecha"}, AHORA) is None
    assert v.edad_horas({"actualizado": "2026-12-03T07:18:13"}, AHORA) is None   # sin zona: no se adivina


def test_decidir_umbrales():
    assert v.decidir(1) == "ok"
    assert v.decidir(v.UMBRAL_RELANZAR_H) == "ok"
    assert v.decidir(v.UMBRAL_RELANZAR_H + 0.1) == "relanzar"
    assert v.decidir(v.UMBRAL_FALLO_H) == "relanzar"
    assert v.decidir(v.UMBRAL_FALLO_H + 0.1) == "falla"


def test_estado_ilegible_se_trata_como_falla():
    assert v.decidir(None) == "falla"


def test_los_umbrales_son_coherentes_con_las_corridas_diarias():
    # Con corridas a las 07:07 y 12:07 y la vigilancia a las 13:37, una corrida normal deja
    # el estado con < 8 h; y el fallo debe saltar antes que el banner de la web (30 h).
    assert v.UMBRAL_RELANZAR_H < v.UMBRAL_FALLO_H <= 30
