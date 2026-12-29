#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =============================================================================
# vigilar_estado.py  —  guardián de la actualización diaria (ORAD)
#
# Lo ejecuta .github/workflows/vigilancia.yml (programado por GitHub, independiente
# de cron-job.org). Lee data/estado.json y decide según la edad de la última
# actualización VERIFICADA:
#
#   ok         edad <= UMBRAL_RELANZAR_H   nada que hacer
#   relanzar   edad >  UMBRAL_RELANZAR_H   el disparador externo no corrió: se lanza la
#                                          actualización diaria desde el workflow
#   falla      edad >  UMBRAL_FALLO_H      la corrida de vigilancia termina en ROJO,
#                                          y GitHub avisa por correo
#
# Escribe en $GITHUB_OUTPUT (si existe): accion, edad_horas.
# USO local:  python scripts/vigilar_estado.py
# =============================================================================

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
RUTA_ESTADO = RAIZ / "data" / "estado.json"

UMBRAL_RELANZAR_H = 8     # a las 13:30 (Lima) la última verificación debería tener < 7 h
UMBRAL_FALLO_H = 26       # un día completo sin verificar (el banner de la web avisa a las 30 h)


def edad_horas(estado, ahora=None):
    """Horas desde estado['actualizado'] (ISO con zona). None si falta o es inválido."""
    ahora = ahora or datetime.now(timezone.utc)
    try:
        t = datetime.fromisoformat(estado["actualizado"])
    except (KeyError, TypeError, ValueError):
        return None
    if t.tzinfo is None:
        return None
    return (ahora - t).total_seconds() / 3600


def decidir(edad, relanzar_h=UMBRAL_RELANZAR_H, fallo_h=UMBRAL_FALLO_H):
    """Devuelve 'ok' | 'relanzar' | 'falla'."""
    if edad is None or edad > fallo_h:
        return "falla"
    if edad > relanzar_h:
        return "relanzar"
    return "ok"


def main():
    try:
        estado = json.loads(RUTA_ESTADO.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        estado = {}
    edad = edad_horas(estado)
    accion = decidir(edad)
    texto = "desconocida" if edad is None else f"{edad:.1f} h"
    print(f"Última actualización verificada: {estado.get('actualizado')} (hace {texto}) -> {accion}")
    salida = os.environ.get("GITHUB_OUTPUT")
    if salida:
        with open(salida, "a", encoding="utf-8") as f:
            f.write(f"accion={accion}\nedad_horas={'' if edad is None else round(edad, 1)}\n")
    if accion == "falla":
        print(f"::error::La actualización diaria lleva más de {UMBRAL_FALLO_H} h sin verificarse "
              f"(o estado.json no se pudo leer). Revisa Actions y el disparador cron-job.org.")
    return accion


if __name__ == "__main__":
    # El código de salida no marca fallo aquí: el workflow lo decide después de intentar relanzar.
    main()
