import csv

import controles_calidad as cc
import generar_serie as gs
from conftest import RAIZ


def _dia_real():
    return gs.extraer_dia(cc.leer_todos(RAIZ / "xls"))


def test_extraer_dia_produce_todas_las_tablas():
    fecha, tablas = _dia_real()
    assert len(fecha) == 10 and fecha[4] == "-"
    assert len(tablas["fact_pliego_diario"]) == 1
    assert len(tablas["fact_gore_diario"]) >= 26
    for nombre, filas in tablas.items():
        assert filas, f"{nombre} quedó vacía"


def test_escribir_dos_veces_es_idempotente(tmp_path):
    fecha, tablas = _dia_real()
    gs.escribir({fecha: tablas}, carpeta=tmp_path)
    primero = {p.name: p.read_bytes() for p in tmp_path.glob("*.csv")}
    gs.escribir({fecha: tablas}, carpeta=tmp_path)
    segundo = {p.name: p.read_bytes() for p in tmp_path.glob("*.csv")}
    assert primero == segundo


def test_una_fecha_nueva_agrega_y_la_misma_fecha_reemplaza(tmp_path):
    fecha, tablas = _dia_real()
    gs.escribir({fecha: tablas}, carpeta=tmp_path)
    n1 = len(list(csv.DictReader(open(tmp_path / "fact_ue_diario.csv", encoding="utf-8"))))
    otra = {t: [{**f, "fecha": "2099-01-01"} for f in filas] for t, filas in tablas.items()}
    gs.escribir({"2099-01-01": otra}, carpeta=tmp_path)
    n2 = len(list(csv.DictReader(open(tmp_path / "fact_ue_diario.csv", encoding="utf-8"))))
    assert n2 == 2 * n1
    gs.escribir({"2099-01-01": otra}, carpeta=tmp_path)
    n3 = len(list(csv.DictReader(open(tmp_path / "fact_ue_diario.csv", encoding="utf-8"))))
    assert n3 == n2


def test_dimensiones_cubren_las_claves_de_los_hechos():
    serie = RAIZ / "data" / "serie"
    for hecho, dim, clave in [("fact_ue_diario", "dim_ue", "ue_codigo"),
                              ("fact_gore_diario", "dim_gore", "gore_codigo"),
                              ("fact_funcion_diario", "dim_funcion", "funcion_codigo")]:
        en_hecho = {r[clave] for r in csv.DictReader(open(serie / f"{hecho}.csv", encoding="utf-8"))}
        en_dim = {r[clave] for r in csv.DictReader(open(serie / f"{dim}.csv", encoding="utf-8"))}
        assert en_hecho <= en_dim, f"{hecho}: claves sin dimensión {en_hecho - en_dim}"
