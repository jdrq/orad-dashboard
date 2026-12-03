#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =============================================================================
# enviar_reporte.py  —  envía por correo el informe quincenal (borrador en Word)
# ORAD - Gobierno Regional de Lambayeque
#
# POR DEFECTO NO ENVÍA NADA: muestra qué enviaría (modo prueba). Para enviar de verdad hacen
# falta DOS cosas a la vez: la opción --enviar y la variable de entorno ORAD_ENVIO_AUTORIZADO=si.
#
# Las claves y direcciones NUNCA van en el código ni en el repositorio: se leen de variables de
# entorno (en GitHub Actions, de "Secrets"):
#   SMTP_HOST, SMTP_PORT (587 por defecto), SMTP_USER, SMTP_PASS   servidor de correo
#   MAIL_FROM   remitente (por defecto SMTP_USER)
#   MAIL_TO     destinatario(s), separados por coma
#   MAIL_CC     con copia (opcional)
#
# SEGURIDAD: se niega a enviar un documento que todavía tenga marcadores sin llenar
# ("[Nombre del destinatario]", etc.) y nunca imprime direcciones completas ni la clave.
#
# USO:  python scripts/enviar_reporte.py reportes/oficio_...docx reportes/informe_...docx
#       python scripts/enviar_reporte.py ARCHIVOS... --enviar      (con ORAD_ENVIO_AUTORIZADO=si)
# =============================================================================

import argparse
import mimetypes
import os
import smtplib
import ssl
import sys
from email.message import EmailMessage
from pathlib import Path

MARCADORES = ("[Nombre del", "[Cargo del")
TIPO_DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


def ocultar(direccion):
    """juan.perez@dominio.gob.pe -> j***@dominio.gob.pe (para los registros públicos de Actions)."""
    usuario, _, dominio = direccion.strip().partition("@")
    return f"{usuario[:1]}***@{dominio}" if dominio else "***"


def lista(texto):
    return [x.strip() for x in (texto or "").split(",") if x.strip()]


def marcadores_sin_llenar(ruta):
    """Devuelve los marcadores de plantilla que siguen en el .docx (vacío = listo para enviar)."""
    from docx import Document
    d = Document(ruta)
    textos = [p.text for p in d.paragraphs]
    textos += [p.text for s in d.sections for p in s.header.paragraphs]
    return sorted({m for t in textos for m in MARCADORES if m in t})


def asunto_y_cuerpo(archivos):
    crudo = next((Path(a).stem.split("quincenal_")[-1] for a in archivos), "")
    try:
        d, h = crudo.split("_a_")
        periodo = f"{d[8:10]}/{d[5:7]}/{d[:4]} al {h[8:10]}/{h[5:7]}/{h[:4]}"
    except (ValueError, IndexError):
        periodo = crudo
    asunto = f"Seguimiento quincenal de ejecución de inversiones – Pliego 452 ({periodo})"
    cuerpo = (
        "Estimado(a):\n\n"
        "Se remite adjunto el seguimiento quincenal de la ejecución presupuestal de las inversiones del "
        f"Pliego 452 – Gobierno Regional de Lambayeque, correspondiente al periodo {periodo}.\n\n"
        "Los documentos son BORRADORES en formato Word, generados a partir de Consulta Amigable del MEF, "
        "para su revisión, numeración y firma.\n\n"
        "Atentamente,\nOficina Regional de Administración\n\n"
        "(Mensaje generado automáticamente por el dashboard ORAD.)\n")
    return asunto, cuerpo


def construir_mensaje(archivos, entorno=None):
    e = os.environ if entorno is None else entorno
    para, cc = lista(e.get("MAIL_TO")), lista(e.get("MAIL_CC"))
    remitente = e.get("MAIL_FROM") or e.get("SMTP_USER", "")
    if not para:
        raise SystemExit("Falta MAIL_TO (destinatario).")
    if not remitente:
        raise SystemExit("Falta MAIL_FROM o SMTP_USER (remitente).")
    msg = EmailMessage()
    msg["From"], msg["To"] = remitente, ", ".join(para)
    if cc:
        msg["Cc"] = ", ".join(cc)
    asunto, cuerpo = asunto_y_cuerpo(archivos)
    msg["Subject"] = asunto
    msg.set_content(cuerpo)
    for a in archivos:
        ruta = Path(a)
        tipo = TIPO_DOCX if ruta.suffix == ".docx" else (mimetypes.guess_type(ruta.name)[0] or "application/octet-stream")
        mayor, menor = tipo.split("/", 1)
        msg.add_attachment(ruta.read_bytes(), maintype=mayor, subtype=menor, filename=ruta.name)
    return msg


def enviar(msg, entorno=None):
    e = os.environ if entorno is None else entorno
    faltan = [v for v in ("SMTP_HOST", "SMTP_USER", "SMTP_PASS") if not e.get(v)]
    if faltan:
        raise SystemExit("Faltan variables de entorno para enviar: " + ", ".join(faltan))
    puerto = int(e.get("SMTP_PORT") or 587)
    destinos = lista(msg["To"]) + lista(msg.get("Cc"))
    ctx = ssl.create_default_context()
    if puerto == 465:
        with smtplib.SMTP_SSL(e["SMTP_HOST"], puerto, context=ctx, timeout=60) as s:
            s.login(e["SMTP_USER"], e["SMTP_PASS"])
            s.send_message(msg, to_addrs=destinos)
    else:
        with smtplib.SMTP(e["SMTP_HOST"], puerto, timeout=60) as s:
            s.starttls(context=ctx)
            s.login(e["SMTP_USER"], e["SMTP_PASS"])
            s.send_message(msg, to_addrs=destinos)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Envía por correo el informe quincenal (modo prueba por defecto).")
    ap.add_argument("archivos", nargs="+", help="archivos .docx a adjuntar")
    ap.add_argument("--enviar", action="store_true", help="envía de verdad (requiere ORAD_ENVIO_AUTORIZADO=si)")
    a = ap.parse_args(argv)
    for f in a.archivos:
        if not Path(f).exists():
            raise SystemExit(f"No existe: {f}")
    sin_llenar = {f: marcadores_sin_llenar(f) for f in a.archivos if f.endswith(".docx")}
    pendientes = {f: m for f, m in sin_llenar.items() if m}
    msg = construir_mensaje(a.archivos)
    print(f"Asunto:  {msg['Subject']}")
    print(f"De:      {ocultar(msg['From'])}")
    print("Para:    " + ", ".join(ocultar(x) for x in lista(msg["To"])))
    if msg["Cc"]:
        print("Copia:   " + ", ".join(ocultar(x) for x in lista(msg["Cc"])))
    print("Adjuntos: " + ", ".join(Path(f).name for f in a.archivos))
    if pendientes:
        for f, m in pendientes.items():
            print(f"[BLOQUEADO] {Path(f).name} tiene marcadores sin llenar: {', '.join(m)}")
        raise SystemExit("No se envía: completa los datos del documento (ORAD_PARA, ORAD_CARGO_PARA, ORAD_DE, ORAD_CARGO_DE).")
    if not a.enviar:
        print("\nMODO PRUEBA: no se envió nada. Para enviar: --enviar y ORAD_ENVIO_AUTORIZADO=si")
        return "prueba"
    if os.environ.get("ORAD_ENVIO_AUTORIZADO", "").lower() != "si":
        raise SystemExit("Envío no autorizado: falta ORAD_ENVIO_AUTORIZADO=si. No se envió nada.")
    enviar(msg)
    print("\nCorreo enviado.")
    return "enviado"


if __name__ == "__main__":
    main()
