#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =============================================================================
# reporte_oficio.py  —  informe quincenal en el FORMATO DE DOCUMENTO DEL GORE
# ORAD - Gobierno Regional de Lambayeque
#
# Toma el estilo de los documentos de gestión del Gobierno Regional (membrete, lema del año,
# número de documento, destinatario con cargo, ASUNTO, REFERENCIA, texto narrativo con cifras,
# "Atentamente;" y bloque de firma, paginación n/N) y lo llena con los datos de la serie diaria.
#
# Genera DOS archivos Word editables en reportes/ (carpeta que NO se sube a Git):
#   1. el documento narrativo (2-3 páginas)             oficio_quincenal_<desde>_a_<hasta>.docx
#   2. el informe técnico con tablas y gráfico (anexo)  informe_quincenal_<desde>_a_<hasta>.docx
#      (es el que ya producía scripts/reporte_quincenal.py)
#
# IMPORTANTE: es un BORRADOR. No lleva firma digital ni número oficial: el número lo asigna el
# sistema de trámite documentario y la firma la pone la persona responsable.
#
# USO (desde la raíz del repo):
#   python scripts/reporte_oficio.py                        última quincena completa
#   python scripts/reporte_oficio.py --quincena 2026-11-2
#   python scripts/reporte_oficio.py --sin-anexo            solo el documento narrativo
#
# DATOS DEL DOCUMENTO (de menor a mayor prioridad):
#   valores por defecto  <  reportes/datos_firma.json  <  variables de entorno ORAD_*
#   Claves: tipo, numero, para, cargo_para, de, cargo_de, area_emisora, lugar, lema,
#           referencias (lista).   Entorno: ORAD_TIPO, ORAD_NUMERO, ORAD_PARA, ORAD_CARGO_PARA,
#           ORAD_DE, ORAD_CARGO_DE, ORAD_AREA, ORAD_LEMA
# Requiere: pip install -r requirements-reporte.txt
# =============================================================================

import argparse
import calendar
import json
import os
import sys
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import alertas as al                       # noqa: E402
import reporte_quincenal as rq             # noqa: E402
from reporte_quincenal import (            # noqa: E402
    Cm, Pt, WD_ALIGN_PARAGRAPH, OxmlElement, qn, MESES, PERU, RAIZ, SALIDA,
    avance, corto, f_fecha, indice, n, ultima_quincena_completa, rango_quincena)

ESCUDO = RAIZ / "img" / "escudo.png"

# Valores por defecto. Lo que dependa de la persona o del año se sobreescribe con
# reportes/datos_firma.json o con variables de entorno (ver arriba).
DEFECTOS = {
    "tipo": "INFORME",                       # INFORME | OFICIO | MEMORANDO | OFICIO MÚLTIPLE
    "numero": "______-2026-GR.LAMB/ORAD",    # lo asigna el trámite documentario
    "para": "[Nombre del destinatario]",
    "cargo_para": "[Cargo del destinatario]",
    "de": "[Nombre del remitente]",
    "cargo_de": "[Cargo del remitente]",
    "area_emisora": "OFICINA REGIONAL DE ADMINISTRACIÓN",
    "lugar": "Chiclayo",
    "lema": "Año de la Esperanza y el Fortalecimiento de la Democracia",
    "referencias": [
        "Ley N° 32513, Ley de Presupuesto del Sector Público para el Año Fiscal 2026.",
        "Decreto Legislativo N° 1440, Decreto Legislativo del Sistema Nacional de Presupuesto Público.",
        "Directiva N° 0001-2024-EF/50.01.",
    ],
}
ENTORNO = {"tipo": "ORAD_TIPO", "numero": "ORAD_NUMERO", "para": "ORAD_PARA", "cargo_para": "ORAD_CARGO_PARA",
           "de": "ORAD_DE", "cargo_de": "ORAD_CARGO_DE", "area_emisora": "ORAD_AREA", "lema": "ORAD_LEMA"}


def leer_datos(ruta=None, entorno=None):
    datos = dict(DEFECTOS)
    ruta = Path(ruta) if ruta else SALIDA / "datos_firma.json"
    if ruta.exists():
        datos.update(json.loads(ruta.read_text(encoding="utf-8-sig")))
    entorno = os.environ if entorno is None else entorno
    for clave, var in ENTORNO.items():
        if entorno.get(var, "").strip():
            datos[clave] = entorno[var].strip()
    return datos


# ---------------------------------------------------------------- cifras y redacción
def soles(v):
    return f"S/ {v:,.2f}"


def porc(v):
    return f"{v:.2f} %"


def fecha_larga(d):
    return f"{d.day} de {MESES[d.month - 1]} de {d.year}"


def referencia_lineal(fecha):
    """Porcentaje del año transcurrido al `fecha` (referencia simple, NO normativa)."""
    return ((fecha.month - 1) + fecha.day / calendar.monthrange(fecha.year, fecha.month)[1]) / 12 * 100


def calificar(av, ref):
    """Palabra con la que se describe el avance frente a la referencia lineal."""
    brecha = ref - av
    if brecha >= 15:
        return "críticamente bajo"
    if brecha >= 5:
        return "por debajo de lo esperado"
    if brecha <= -5:
        return "por encima de lo esperado"
    return "acorde con lo esperado"


def cifras_periodo(desde, hasta, carpeta=al.SERIE):
    """Reúne todo lo que necesita la redacción (sin tocar Word)."""
    leer = lambda nombre: al.leer(nombre, carpeta)
    pliego = sorted(leer("fact_pliego_diario"), key=lambda f: f["fecha"])
    base, cierre = rq.cortes([f["fecha"] for f in pliego], desde, hasta)
    p0 = next(f for f in pliego if f["fecha"] == base)
    p1 = next(f for f in pliego if f["fecha"] == cierre)
    try:
        cierres = rq.gc.calcular()
    except Exception:
        cierres = None
    corte_mes = None
    if hasta.day == calendar.monthrange(hasta.year, hasta.month)[1] and rq.cierre_disponible(cierres, hasta.year, hasta.month):
        p1 = rq.ajustar_a_cierre(p1, cierres, hasta.month)
        corte_mes = hasta.month
    if desde.day == 1 and rq.cierre_disponible(cierres, desde.year, desde.month - 1):
        p0 = rq.ajustar_a_cierre(p0, cierres, desde.month - 1)
    ue = [f for f in leer("fact_ue_diario") if f["fecha"] == cierre]
    rubro = [f for f in leer("fact_rubro_diario") if f["fecha"] == cierre and f["ambito"] == "PLIEGO"]
    funcion = [f for f in leer("fact_funcion_diario") if f["fecha"] == cierre]
    a1 = al.calcular(carpeta, hasta=cierre)
    return {"desde": desde, "hasta": hasta, "base": base, "cierre": cierre, "p0": p0, "p1": p1,
            "ue": ue, "rubro": rubro, "funcion": funcion, "alertas": a1, "corte_mes": corte_mes}


def _saldos(f):
    return n(f, "pim") - n(f, "certificacion"), n(f, "pim") - n(f, "compromiso_anual"), n(f, "pim") - n(f, "devengado")


def _frase_unidad(f, nombre_clave):
    por_cert, por_comp, _ = _saldos(f)
    return (f"{corto(f[nombre_clave], 60)} ({porc(avance(f))} de un PIM de {soles(n(f, 'pim'))}; "
            f"saldo por certificar {soles(por_cert)} y por comprometer {soles(por_comp)})")


def redactar(c, datos):
    """Devuelve la lista de párrafos del cuerpo (texto plano) y las disposiciones."""
    p0, p1, cierre = c["p0"], c["p1"], date.fromisoformat(c["cierre"])
    pim, dev = n(p1, "pim"), n(p1, "devengado")
    av, saldo = avance(p1), pim - dev
    ref = referencia_lineal(cierre)
    por_cert, por_comp, _ = _saldos(p1)
    dev_q, pim_q = dev - n(p0, "devengado"), pim - n(p0, "pim")
    meses_restantes = 12 - cierre.month
    cuerpo = []

    cuerpo.append(
        f"Es grato dirigirme a Usted para saludarlo cordialmente y, en atención a los documentos de la referencia, "
        f"comunicar que se ha efectuado el seguimiento a la ejecución presupuestal de las inversiones del Pliego 452 "
        f"Gobierno Regional del Departamento de Lambayeque, con información de Consulta Amigable del MEF (Ejecución del "
        f"Gasto, solo proyectos) al {fecha_larga(cierre)}, correspondiente al periodo {periodo_texto(c)}.")

    restante = (f"quedando únicamente {meses_restantes} {'mes' if meses_restantes == 1 else 'meses'} para ejecutar"
                if meses_restantes else "al cierre del año fiscal, por ejecutar")
    cuerpo.append(
        f"Del análisis realizado se determina que el Pliego registra un Presupuesto Institucional Modificado (PIM) de "
        f"{soles(pim)}, con una certificación de {soles(n(p1, 'certificacion'))}, un compromiso anual de "
        f"{soles(n(p1, 'compromiso_anual'))} y un devengado de {soles(dev)}, lo que equivale a una ejecución global de "
        f"{porc(av)}. Frente a una referencia lineal de {porc(ref)} del año transcurrido (referencia de seguimiento, no "
        f"normativa), el avance resulta {calificar(av, ref)}, {restante} el {porc(100 - av)} restante del presupuesto "
        f"(saldo por devengar de {soles(saldo)}), con un saldo pendiente por certificar de {soles(por_cert)} y un monto "
        f"pendiente por comprometer de {soles(por_comp)}.")

    cambio_pim = ("sin variación" if not pim_q else f"{'un aumento' if pim_q > 0 else 'una reducción'} de {soles(abs(pim_q))}")
    puesto = c["alertas"]["ranking_gores"]["actual"]
    frase_puesto = (f" Por nivel de avance, el Gobierno Regional ocupa el puesto {puesto['puesto']} de "
                    f"{puesto['total']} gobiernos regionales." if puesto else "")
    cuerpo.append(
        f"En el periodo se devengaron {soles(dev_q)}, y el PIM registró {cambio_pim}; el avance pasó de "
        f"{porc(avance(p0))} a {porc(av)}.{frase_puesto}")

    ues = [f for f in c["ue"] if n(f, "pim") > 0]
    mayores = sorted(ues, key=lambda f: -(n(f, "pim") - n(f, "devengado")))[:3]
    if mayores:
        cuerpo.append(
            "Sobre el particular, el principal saldo por devengar se concentra en: "
            + "; ".join(_frase_unidad(f, "ue_nombre") for f in mayores) + ".")
    # materialidad: una unidad con PIM mínimo (menos de 1 % del Pliego) no es "la de menor avance"
    menor = min((f for f in ues if n(f, "pim") >= 0.01 * pim), key=avance, default=None)
    if menor is not None and menor not in mayores:
        cuerpo.append(f"A su vez, la unidad ejecutora con menor nivel de avance es {_frase_unidad(menor, 'ue_nombre')}.")

    rubros = [f for f in c["rubro"] if n(f, "pim") > 0]
    if rubros:
        r_saldo = sorted(rubros, key=lambda f: -(n(f, "pim") - n(f, "devengado")))[:2]
        r_mejor = max(rubros, key=avance)
        cuerpo.append(
            "Por fuente de financiamiento (rubro), destacan por su mayor saldo por devengar "
            + " y ".join(_frase_unidad(f, "rubro_nombre") for f in r_saldo)
            + f"; en contraste, el mejor desempeño corresponde a {corto(r_mejor['rubro_nombre'], 60)} con {porc(avance(r_mejor))}.")

    funciones = [f for f in c["funcion"] if n(f, "pim") > 0]
    if funciones:
        f_bajas = sorted((f for f in funciones if n(f, "pim") >= 0.02 * pim), key=avance)[:2] or sorted(funciones, key=avance)[:2]
        f_alta = max(funciones, key=avance)
        cuerpo.append(
            "Por función, muestran los menores niveles de avance "
            + " y ".join(f"{corto(f['funcion_nombre'], 40)} ({porc(avance(f))})" for f in f_bajas)
            + f", mientras que {corto(f_alta['funcion_nombre'], 40)} alcanza {porc(avance(f_alta))}.")

    a4 = [a for a in c["alertas"]["alertas"] if a["regla"] == "A4"]
    a5 = [a for a in c["alertas"]["alertas"] if a["regla"] == "A5"]
    if a4:
        total4 = sum(a["saldo_por_devengar"] for a in a4)
        nombres = "; ".join(corto(a["ambito"], 80) for a in a4[:3])
        cuerpo.append(
            f"Asimismo, se identifican {len(a4)} proyecto(s) con PIM de al menos {soles(al.PIM_PROYECTO_GRANDE)} que aún no "
            f"registran devengado, por un PIM conjunto de {soles(total4)}: {nombres}"
            f"{'; entre otros' if len(a4) > 3 else ''}.")
    if a5:
        cuerpo.append(f"Además, {len(a5)} proyecto(s) de gran tamaño con avance menor a {al.AVANCE_BAJO:.0f} % no registran "
                      f"nuevo devengado en los últimos {al.DIAS_PROYECTO} días.")

    dispo = []
    if mayores:
        dispo.append("las unidades ejecutoras con mayor saldo por devengar (" + ", ".join(f["ue_codigo"] for f in mayores)
                     + ") sustenten su programación de devengado hasta el cierre del ejercicio")
    if a4:
        dispo.append("los responsables de los proyectos sin devengado informen el estado de su proceso y la fecha estimada del "
                     "primer devengado, o se evalúen las modificaciones presupuestarias que correspondan según la normativa vigente")
    if a5:
        dispo.append("se revisen con las áreas competentes las causas de la falta de movimiento de los proyectos observados")
    if dispo:
        cuerpo.append("En ese contexto, se recomienda que " + "; que ".join(dispo) + ".")
    if meses_restantes <= 2:
        cuerpo.append("Se recuerda que los saldos presupuestales no devengados al 31 de diciembre no pueden ejecutarse "
                      "en el siguiente año fiscal, por lo que se requiere priorizar su atención.")
    return cuerpo


def periodo_texto(c):
    d, h = c["desde"], c["hasta"]
    if (d.year, d.month) == (h.year, h.month):
        return f"del {d.day} al {h.day} de {MESES[h.month - 1]} de {h.year}"
    return f"del {f_fecha(d.isoformat())} al {f_fecha(h.isoformat())}"


# ---------------------------------------------------------------- Word
def _campo(parrafo, instruccion):
    campo = OxmlElement("w:fldSimple")
    campo.set(qn("w:instr"), instruccion)
    r = OxmlElement("w:r")
    t = OxmlElement("w:t")
    t.text = "1"
    r.append(t)
    campo.append(r)
    parrafo._p.append(campo)


def _linea(doc, texto, negrita=False, tam=None, alinear=None, despues=None, antes=None):
    p = doc.add_paragraph()
    r = p.add_run(texto)
    r.bold = negrita
    if tam:
        r.font.size = Pt(tam)
    if alinear is not None:
        p.alignment = alinear
    if despues is not None:
        p.paragraph_format.space_after = Pt(despues)
    if antes is not None:
        p.paragraph_format.space_before = Pt(antes)
    return p


def construir_documento(c, datos, hoy=None, mencionar_anexo=True):
    hoy = hoy or datetime.now(PERU).date()
    doc = rq.preparar_documento()
    sec = doc.sections[0]
    sec.top_margin, sec.left_margin, sec.right_margin = Cm(2.5), Cm(2.5), Cm(2.5)

    # Membrete (encabezado de página)
    enc = sec.header
    enc.is_linked_to_previous = False
    p = enc.paragraphs[0]
    if ESCUDO.exists():
        p.add_run().add_picture(str(ESCUDO), height=Cm(1.6))
    p.add_run("  GOBIERNO REGIONAL LAMBAYEQUE").bold = True
    for linea in ("SEDE CENTRAL", datos["area_emisora"]):
        q = enc.add_paragraph(linea)
        q.paragraph_format.space_after = Pt(0)
        q.runs[0].font.size = Pt(9)
    # Pie: n/N
    pie = sec.footer.paragraphs[0]
    for r in list(pie.runs):
        r.text = ""
    for fld in list(pie._p):
        if fld.tag == qn("w:fldSimple"):
            pie._p.remove(fld)
    pie.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    _campo(pie, "PAGE")
    pie.add_run("/")
    _campo(pie, "NUMPAGES")

    _linea(doc, datos["lema"], tam=9, alinear=WD_ALIGN_PARAGRAPH.CENTER, antes=6, despues=2)
    _linea(doc, f"{datos['lugar']} {fecha_larga(hoy)}", alinear=WD_ALIGN_PARAGRAPH.RIGHT, despues=12)
    _linea(doc, f"{datos['tipo']} N° {datos['numero']}", negrita=True, tam=12, despues=12)
    _linea(doc, datos["para"], negrita=True, despues=0)
    _linea(doc, datos["cargo_para"], despues=12)

    def campo(etiqueta, valor):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent, p.paragraph_format.first_line_indent = Cm(3), Cm(-3)
        p.paragraph_format.tab_stops.add_tab_stop(Cm(3))
        p.paragraph_format.space_after = Pt(4)
        p.add_run(f"{etiqueta}:\t" if etiqueta else "\t").bold = True
        p.add_run(valor)
        return p

    campo("ASUNTO", f"SEGUIMIENTO DE LA EJECUCIÓN DE INVERSIONES DEL PLIEGO 452 AL {fecha_larga(date.fromisoformat(c['cierre'])).upper()} "
                    f"(QUINCENA {periodo_texto(c).upper()})")
    refs = datos["referencias"] + ([f"Informe técnico de seguimiento quincenal ({periodo_texto(c)}), adjunto."] if mencionar_anexo else [])
    for i, ref in enumerate(refs):
        campo("REFERENCIA" if i == 0 else "", f"{'abcdefgh'[i]}. {ref}")
    doc.add_paragraph().paragraph_format.space_after = Pt(2)

    for texto in redactar(c, datos):
        p = doc.add_paragraph(texto)
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.space_after = Pt(8)
    cierre = ("Finalmente, se remite adjunto el informe técnico con el detalle por unidad ejecutora, fuente, función, proyectos y alertas. "
              if mencionar_anexo else "")
    p = doc.add_paragraph(cierre + "Sin otro particular, es propicia la oportunidad para expresarle mi consideración y estima.")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    _linea(doc, "Atentamente;", antes=10, despues=48)
    f = _linea(doc, "[ESPACIO PARA FIRMA — BORRADOR SIN FIRMAR]", tam=8, alinear=WD_ALIGN_PARAGRAPH.CENTER, despues=2)
    f.runs[0].italic = True
    _linea(doc, datos["de"], negrita=True, alinear=WD_ALIGN_PARAGRAPH.CENTER, despues=0)
    _linea(doc, datos["cargo_de"], alinear=WD_ALIGN_PARAGRAPH.CENTER, despues=0)
    return doc


def generar(desde, hasta, datos=None, carpeta=al.SERIE, salida=None, con_anexo=True):
    """Crea el documento narrativo (y, si se pide, el informe técnico). Devuelve las rutas."""
    datos = datos or leer_datos()
    c = cifras_periodo(desde, hasta, carpeta)
    doc = construir_documento(c, datos, mencionar_anexo=con_anexo)
    salida = Path(salida) if salida else SALIDA
    salida.mkdir(parents=True, exist_ok=True)
    destino = salida / f"oficio_quincenal_{desde.isoformat()}_a_{hasta.isoformat()}.docx"
    doc.save(destino)
    rutas = [destino]
    if con_anexo:
        anexo, *_ = rq.generar(desde, hasta, carpeta, salida=salida / f"informe_quincenal_{desde.isoformat()}_a_{hasta.isoformat()}.docx")
        rutas.append(anexo)
    return rutas, c


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description="Informe quincenal en el formato de documento del GORE.")
    ap.add_argument("--quincena", help="AAAA-MM-1 o AAAA-MM-2")
    ap.add_argument("--sin-anexo", action="store_true", help="no genera el informe técnico adjunto")
    ap.add_argument("--salida", help="carpeta de salida (por defecto reportes/)")
    a = ap.parse_args()
    desde, hasta = rango_quincena(a.quincena) if a.quincena else ultima_quincena_completa(datetime.now(PERU).date())
    rutas, c = generar(desde, hasta, salida=a.salida, con_anexo=not a.sin_anexo)
    for r in rutas:
        print(f"Creado: {r}")
    print(f"Periodo {desde:%d/%m/%Y} – {hasta:%d/%m/%Y} · cierre {f_fecha(c['cierre'])}")


if __name__ == "__main__":
    main()
