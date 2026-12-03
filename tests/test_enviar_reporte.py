import pytest

import enviar_reporte as er

ENTORNO = {"MAIL_TO": "jefe@ejemplo.gob.pe, otro@ejemplo.gob.pe", "MAIL_CC": "yo@ejemplo.com",
           "SMTP_USER": "bot@ejemplo.com", "SMTP_HOST": "smtp.ejemplo.com", "SMTP_PASS": "clave-secreta"}


def _docx(tmp_path, texto, nombre="oficio_quincenal_2026-11-16_a_2026-11-30.docx"):
    from docx import Document
    d = Document()
    d.add_paragraph(texto)
    ruta = tmp_path / nombre
    d.save(ruta)
    return str(ruta)


def test_ocultar_direcciones():
    assert er.ocultar("juan.perez@dominio.gob.pe") == "j***@dominio.gob.pe"
    assert er.ocultar("sin-arroba") == "***"


def test_mensaje_tiene_destinatarios_copia_y_adjunto(tmp_path):
    msg = er.construir_mensaje([_docx(tmp_path, "hola")], ENTORNO)
    assert er.lista(msg["To"]) == ["jefe@ejemplo.gob.pe", "otro@ejemplo.gob.pe"]
    assert msg["Cc"] == "yo@ejemplo.com" and msg["From"] == "bot@ejemplo.com"
    assert "16/11/2026 al 30/11/2026" in msg["Subject"]
    assert [a.get_filename() for a in msg.iter_attachments()] == ["oficio_quincenal_2026-11-16_a_2026-11-30.docx"]


def test_sin_destinatario_no_se_arma_el_mensaje(tmp_path):
    with pytest.raises(SystemExit):
        er.construir_mensaje([_docx(tmp_path, "x")], {"SMTP_USER": "bot@ejemplo.com"})


def test_marcadores_sin_llenar_bloquean_el_envio(tmp_path, monkeypatch):
    for k, v in ENTORNO.items():
        monkeypatch.setenv(k, v)
    monkeypatch.setenv("ORAD_ENVIO_AUTORIZADO", "si")
    llamadas = []
    monkeypatch.setattr(er, "enviar", lambda *a, **k: llamadas.append(1))
    with pytest.raises(SystemExit):
        er.main([_docx(tmp_path, "Para: [Nombre del destinatario]"), "--enviar"])
    assert llamadas == []


def test_por_defecto_es_modo_prueba_y_no_envia(tmp_path, monkeypatch):
    for k, v in ENTORNO.items():
        monkeypatch.setenv(k, v)
    monkeypatch.setattr(er, "enviar", lambda *a, **k: pytest.fail("no debía enviar"))
    assert er.main([_docx(tmp_path, "listo")]) == "prueba"


def test_enviar_exige_la_autorizacion_explicita(tmp_path, monkeypatch):
    for k, v in ENTORNO.items():
        monkeypatch.setenv(k, v)
    monkeypatch.delenv("ORAD_ENVIO_AUTORIZADO", raising=False)
    monkeypatch.setattr(er, "enviar", lambda *a, **k: pytest.fail("no debía enviar"))
    with pytest.raises(SystemExit):
        er.main([_docx(tmp_path, "listo"), "--enviar"])


def test_con_autorizacion_envia_una_vez_y_sin_imprimir_la_clave(tmp_path, monkeypatch, capsys):
    for k, v in ENTORNO.items():
        monkeypatch.setenv(k, v)
    monkeypatch.setenv("ORAD_ENVIO_AUTORIZADO", "si")
    enviados = []
    monkeypatch.setattr(er, "enviar", lambda msg, *a, **k: enviados.append(msg))
    assert er.main([_docx(tmp_path, "listo"), "--enviar"]) == "enviado"
    assert len(enviados) == 1
    salida = capsys.readouterr().out
    assert "clave-secreta" not in salida and "jefe@ejemplo" not in salida


def test_smtp_se_usa_con_starttls(monkeypatch, tmp_path):
    eventos = []

    class FalsoSMTP:
        def __init__(self, host, puerto, timeout=None): eventos.append(("conecta", host, puerto))
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def starttls(self, context=None): eventos.append("starttls")
        def login(self, u, p): eventos.append(("login", u))
        def send_message(self, msg, to_addrs=None): eventos.append(("envia", sorted(to_addrs)))

    monkeypatch.setattr(er.smtplib, "SMTP", FalsoSMTP)
    msg = er.construir_mensaje([_docx(tmp_path, "x")], ENTORNO)
    er.enviar(msg, dict(ENTORNO, SMTP_PORT="587"))
    assert eventos[:3] == [("conecta", "smtp.ejemplo.com", 587), "starttls", ("login", "bot@ejemplo.com")]
    assert eventos[3] == ("envia", ["jefe@ejemplo.gob.pe", "otro@ejemplo.gob.pe", "yo@ejemplo.com"])
