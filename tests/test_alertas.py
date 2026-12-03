import csv

import alertas as al
from conftest import RAIZ

MED = ["pia", "pim", "certificacion", "compromiso_anual", "atencion_mensual", "devengado", "girado", "avance_pct"]


def _csv(carpeta, nombre, cols, filas):
    with open(carpeta / f"{nombre}.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for fila in filas:
            w.writerow({c: fila.get(c, 0) for c in cols})


def _serie(tmp_path, ues, proyectos=()):
    """ues: [(codigo, pim, devengado)] para la fecha 2026-12-03; el Pliego avanza 70 %."""
    c_ue = ["fecha", "ue_codigo", "ue_nombre"] + MED
    filas = [{"fecha": "2026-12-03", "ue_codigo": cod, "ue_nombre": "UE " + cod, "pim": pim,
              "certificacion": pim, "devengado": dev, "avance_pct": round(dev / pim * 100, 1)}
             for cod, pim, dev in ues]
    _csv(tmp_path, "fact_ue_diario", c_ue, filas)
    _csv(tmp_path, "fact_pliego_diario", ["fecha", "pliego_codigo", "pliego_nombre"] + MED,
         [{"fecha": "2026-12-03", "pliego_codigo": "452", "pliego_nombre": "P", "avance_pct": 70.0}])
    c_p = ["fecha", "ue_codigo", "proyecto_codigo", "proyecto_nombre"] + MED
    _csv(tmp_path, "fact_proyecto_diario", c_p,
         [{"fecha": "2026-12-03", "ue_codigo": "001-855", "proyecto_codigo": cod, "proyecto_nombre": "Proy " + cod,
           "pim": pim, "devengado": dev, "avance_pct": 0 if not dev else round(dev / pim * 100, 1)}
          for cod, pim, dev in proyectos])
    _csv(tmp_path, "fact_gore_diario", ["fecha", "gore_codigo", "gore_nombre"] + MED,
         [{"fecha": "2026-12-03", "gore_codigo": "452", "gore_nombre": "LAMBAYEQUE", "avance_pct": 70.0}])
    return tmp_path


def test_a1_distingue_media_y_alta(tmp_path):
    r = al.calcular(_serie(tmp_path, [("A", 1000, 640), ("B", 1000, 500), ("C", 1000, 690)]))
    por_ue = {a["ambito"].split()[0]: a["nivel"] for a in r["alertas"] if a["regla"] == "A1"}
    assert por_ue == {"A": "media", "B": "alta"}          # C está a 1 punto: sin alerta


def test_a4_proyecto_grande_sin_devengado(tmp_path):
    r = al.calcular(_serie(tmp_path, [("A", 1000, 700)],
                           proyectos=[("111", 2_000_000, 0), ("222", 500_000, 0), ("333", 2_000_000, 10)]))
    a4 = [a["ambito"].split()[0] for a in r["alertas"] if a["regla"] == "A4"]
    assert a4 == ["111"]


def test_sin_alertas_cuando_todo_va_parejo(tmp_path):
    r = al.calcular(_serie(tmp_path, [("A", 1000, 700), ("B", 1000, 720)]))
    assert r["total"] == 0 and r["altas"] == 0


def test_datos_reales_son_coherentes():
    r = al.calcular()
    assert r["total"] == len(r["alertas"])
    assert r["altas"] == sum(a["nivel"] == "alta" for a in r["alertas"])
    assert 0 <= r["avance_pliego_pct"] <= 100


def test_markdown_menciona_cada_regla_presente():
    r = al.calcular()
    md = al.a_markdown(r)
    for cod in {a["regla"] for a in r["alertas"]}:
        assert f"## {cod} " in md
