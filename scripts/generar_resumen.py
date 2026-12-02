#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =============================================================================
# generar_resumen.py  —  data/resumen.json: la "foto" más reciente, compacta, para el
# asistente del dashboard (burbuja de preguntas). Sale de data/serie/*.csv (~15 KB, en vez
# de cargar megas de CSV en el navegador). Solo reorganiza cifras existentes: no calcula nada nuevo.
# USO:  python scripts/generar_resumen.py
# =============================================================================

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import alertas as al                       # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
RUTA = RAIZ / "data" / "resumen.json"
MEDIDAS = ["pia", "pim", "certificacion", "compromiso_anual", "atencion_mensual", "devengado", "girado"]


def medidas(f):
    d = {m: int(float(f[m] or 0)) for m in MEDIDAS}
    d["avance_pct"] = float(f["avance_pct"] or 0)
    return d


def calcular(carpeta=al.SERIE):
    leer = lambda n: al.leer(n, carpeta)
    pliego = sorted(leer("fact_pliego_diario"), key=lambda f: f["fecha"])
    fecha = pliego[-1]["fecha"]
    previa = pliego[-2]["fecha"] if len(pliego) > 1 else None
    hoy = lambda filas: [f for f in filas if f["fecha"] == fecha]
    res = {
        "version": 1,
        "fecha_consulta_mef": fecha,
        "pliego": medidas(pliego[-1]),
        "dia_anterior": ({"fecha": previa, "devengado": int(float(pliego[-2]["devengado"]))} if previa else None),
        "ue": sorted(({"codigo": f["ue_codigo"], "nombre": f["ue_nombre"], **medidas(f)} for f in hoy(leer("fact_ue_diario"))),
                     key=lambda x: -x["pim"]),
        "rubro": sorted(({"nombre": f["rubro_nombre"], **medidas(f)} for f in hoy(leer("fact_rubro_diario"))
                         if f["ambito"] == "PLIEGO"), key=lambda x: -x["pim"]),
        "funcion": sorted(({"nombre": f["funcion_nombre"], **medidas(f)} for f in hoy(leer("fact_funcion_diario"))),
                          key=lambda x: -x["pim"]),
        "gores": sorted(({"codigo": f["gore_codigo"], "nombre": f["gore_nombre"], "avance_pct": float(f["avance_pct"] or 0)}
                         for f in hoy(leer("fact_gore_diario"))), key=lambda x: -x["avance_pct"]),
    }
    return res


def ejecutar(destino=RUTA):
    r = calcular()
    Path(destino).write_text(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    return r


if __name__ == "__main__":
    r = ejecutar()
    print(f"resumen.json: {r['fecha_consulta_mef']} · {len(r['ue'])} UE · {len(r['rubro'])} rubros · "
          f"{len(r['funcion'])} funciones · {len(r['gores'])} GORE · {RUTA.stat().st_size / 1024:.1f} KB")
