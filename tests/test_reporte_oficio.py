import re
from datetime import date

import pytest

import reporte_oficio as ro

DATOS = dict(ro.DEFECTOS, para="Persona Prueba", cargo_para="Jefe de Prueba", de="Analista Prueba", cargo_de="Analista")


def test_leer_datos_prioridad_defecto_archivo_entorno(tmp_path):
    ruta = tmp_path / "datos.json"
    ruta.write_text('{"para": "Desde archivo", "cargo_para": "Cargo archivo"}', encoding="utf-8")
    d = ro.leer_datos(ruta, entorno={"ORAD_PARA": "Desde entorno"})
    assert d["para"] == "Desde entorno"          # entorno gana
    assert d["cargo_para"] == "Cargo archivo"    # archivo sobre defecto
    assert d["lugar"] == ro.DEFECTOS["lugar"]    # defecto


def test_calificar_usa_la_brecha_contra_la_referencia_lineal():
    assert ro.calificar(50, 92) == "críticamente bajo"
    assert ro.calificar(80, 92) == "por debajo de lo esperado"
    assert ro.calificar(90, 92) == "acorde con lo esperado"
    assert ro.calificar(99, 92) == "por encima de lo esperado"


def test_referencia_lineal_crece_en_el_anio():
    assert ro.referencia_lineal(date(2026, 1, 31)) == pytest.approx(100 / 12)
    assert ro.referencia_lineal(date(2026, 12, 31)) == pytest.approx(100)


def test_formatos_de_cifras_como_en_los_documentos_del_gore():
    assert ro.soles(161217320) == "S/ 161,217,320.00"
    assert ro.porc(53.2234) == "53.22 %"


@pytest.fixture(scope="module")
def cifras():
    return ro.cifras_periodo(date(2026, 11, 16), date(2026, 11, 30))


def test_redaccion_incluye_las_cifras_del_pliego_y_sin_marcadores(cifras):
    texto = "\n".join(ro.redactar(cifras, DATOS))
    assert ro.soles(float(cifras["p1"]["pim"])) in texto
    assert ro.porc(float(cifras["p1"]["devengado"]) / float(cifras["p1"]["pim"]) * 100) in texto
    assert "Es grato dirigirme" in texto
    assert "[" not in texto
    assert not re.search(r"\b(nan|none|inf)\b", texto.lower())


def test_documento_word_tiene_membrete_referencia_y_firma_en_blanco(cifras, tmp_path):
    from docx import Document
    doc = ro.construir_documento(cifras, DATOS, hoy=date(2026, 12, 3))
    destino = tmp_path / "o.docx"
    doc.save(destino)
    d = Document(destino)
    cuerpo = "\n".join(p.text for p in d.paragraphs)
    assert "GOBIERNO REGIONAL LAMBAYEQUE" in "\n".join(p.text for p in d.sections[0].header.paragraphs)
    for esperado in ("ASUNTO:", "REFERENCIA:", "Atentamente;", "BORRADOR SIN FIRMAR", "Persona Prueba", "3 de diciembre de 2026"):
        assert esperado in cuerpo
    assert "Firmado digitalmente" not in cuerpo          # nunca se simula una firma digital


def test_generar_crea_informe_y_anexo_mensual(tmp_path):
    rutas, c = ro.generar(date(2026, 11, 1), date(2026, 11, 30), datos=DATOS, salida=tmp_path)
    assert c["tipo"] == "mensual"
    assert [r.name for r in rutas] == ["informe_mensual_2026-11-01_a_2026-11-30.docx",
                                       "anexo_tecnico_mensual_2026-11-01_a_2026-11-30.docx"]
    assert all(r.exists() and r.stat().st_size > 5000 for r in rutas)


def test_tipo_de_periodo():
    assert ro.tipo_periodo(date(2026, 11, 1), date(2026, 11, 15)) == "quincenal"
    assert ro.tipo_periodo(date(2026, 11, 1), date(2026, 11, 30)) == "mensual"
    assert ro.tipo_periodo(date(2026, 2, 1), date(2026, 2, 28)) == "mensual"
    assert ro.tipo_periodo(date(2026, 11, 16), date(2026, 11, 30)) == "libre"


def test_ultimo_periodo_segun_el_dia():
    assert ro.ultimo_periodo(date(2026, 12, 16)) == (date(2026, 12, 1), date(2026, 12, 15))
    assert ro.ultimo_periodo(date(2026, 12, 31)) == (date(2026, 12, 1), date(2026, 12, 15))
    assert ro.ultimo_periodo(date(2026, 12, 1)) == (date(2026, 11, 1), date(2026, 11, 30))
    assert ro.ultimo_periodo(date(2026, 12, 10)) == (date(2026, 11, 1), date(2026, 11, 30))
    assert ro.ultimo_periodo(date(2027, 1, 3)) == (date(2026, 12, 1), date(2026, 12, 31))


def test_textos_distintos_para_quincenal_y_mensual():
    q = ro.cifras_periodo(date(2026, 11, 1), date(2026, 11, 15))
    m = ro.cifras_periodo(date(2026, 11, 1), date(2026, 11, 30))
    tq, tm = "\n".join(ro.redactar(q, DATOS)), "\n".join(ro.redactar(m, DATOS))
    assert "primera quincena de noviembre" in tq and "En la quincena se devengaron" in tq
    assert "correspondiente al mes de noviembre" in tm and "En el mes de noviembre se devengaron" in tm
    assert "que el devengado de octubre" in tm            # comparación con el mes anterior (solo mensual)
    assert "que el devengado de octubre" not in tq
