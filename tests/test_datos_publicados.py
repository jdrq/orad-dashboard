"""Revisa que los JSON que lee el dashboard (index.html y chatbot.js) sean válidos y coherentes."""
import json

from conftest import RAIZ

DATA = RAIZ / "data"


def cargar(nombre):
    return json.loads((DATA / nombre).read_text(encoding="utf-8"))


def test_json_del_dashboard_son_validos():
    for nombre in ["estado.json", "alertas.json", "cierres.json", "resumen.json",
                   "calidad_historial.json", "historico_progresivo.json",
                   "historico_semestral.json", "rb_hist_sc_progresivo.json", "semestre1_2026.json"]:
        assert cargar(nombre), nombre


def test_estado_declara_17_archivos_validos():
    e = cargar("estado.json")
    assert e["archivos"]["esperados"] == 17
    assert e["archivos"]["validos"] == e["archivos"]["esperados"]
    assert e["actualizado"]


def test_config_tiene_anio_activo_valido():
    import config_orad as cfg
    assert 2020 <= cfg.anio_activo() <= 2100
    assert cfg.anios_historicos()[-1] == cfg.anio_activo() - 1
