# Informe quincenal en formato GORE y envío por correo

## Qué genera
`python scripts/reporte_oficio.py` crea en `reportes/` (no se sube a Git) **dos Word editables**:
1. `oficio_quincenal_<desde>_a_<hasta>.docx`: documento narrativo de 2 páginas en el estilo de los documentos de gestión del Gobierno Regional (membrete con escudo, lema del año, lugar y fecha, número de documento, destinatario con cargo, ASUNTO, REFERENCIA, párrafos con cifras, "Atentamente;", bloque de firma, paginación n/N).
2. `informe_quincenal_<desde>_a_<hasta>.docx`: el informe técnico con tablas y gráfico (anexo).

Es un **borrador sin firma ni número oficial** (el número lo asigna el trámite documentario y la firma la pone el responsable). Nunca se simula una firma digital.

## Datos que hay que completar
Se leen, de menor a mayor prioridad, de los valores por defecto, de `reportes/datos_firma.json` (en tu PC) y de variables de entorno / *Secrets* de GitHub:

| Dato | JSON | Secret / variable |
|---|---|---|
| Tipo de documento (INFORME, OFICIO, MEMORANDO…) | `tipo` | `ORAD_TIPO` |
| Número | `numero` | `ORAD_NUMERO` |
| Destinatario y cargo | `para`, `cargo_para` | `ORAD_PARA`, `ORAD_CARGO_PARA` |
| Remitente y cargo | `de`, `cargo_de` | `ORAD_DE`, `ORAD_CARGO_DE` |
| Área emisora (membrete) | `area_emisora` | `ORAD_AREA` |
| Lema del año | `lema` | `ORAD_LEMA` |
| Referencias (leyes, directivas) | `referencias` (lista) | solo en el JSON |

## Envío automático (GitHub Actions: `reporte-quincenal.yml`)
Corre los días **1 y 16 de cada mes a las 13:30 (hora Lima)**, genera los documentos y, **solo si está activado**, los envía por correo. Los documentos no se guardan como artefactos (el repositorio es público): únicamente salen por correo.

Pasos de activación (una sola vez), en GitHub → Settings → Secrets and variables → Actions:
1. **Secrets** (pestaña Secrets): `SMTP_HOST`, `SMTP_PORT` (587), `SMTP_USER`, `SMTP_PASS`, `MAIL_FROM`, `MAIL_TO`, opcional `MAIL_CC`, y los `ORAD_*` de la tabla.
   - Con Gmail: `SMTP_HOST=smtp.gmail.com`, `SMTP_PORT=587`, y una **contraseña de aplicación** (requiere verificación en dos pasos), nunca la contraseña normal.
   - Con correo institucional: pedir a Informática el servidor SMTP y si permite envío desde un robot.
2. **Primera prueba**: en `MAIL_TO` pon **tu propio correo**. En Actions → "Informe quincenal" → *Run workflow* con `enviar` marcado.
3. Cuando el documento te parezca bien, cambia `MAIL_TO` al correo del jefe.
4. **Activar el envío programado**: pestaña *Variables* → `ENVIAR_REPORTE` = `si`. Sin esa variable, las corridas programadas solo generan el documento y muestran el resumen del correo (modo prueba).

## Salvaguardas
- `scripts/enviar_reporte.py` **no envía** salvo que se le pase `--enviar` **y** exista `ORAD_ENVIO_AUTORIZADO=si`.
- Se niega a enviar un documento que aún tenga marcadores como `[Nombre del destinatario]`.
- No imprime la clave ni las direcciones completas (los registros de Actions de un repositorio público son visibles).
- El correo dice que los documentos son borradores para revisión y firma.
- Los días 1, el informe usa el cierre del mes anterior, que aún es **provisional** hasta confirmarse (ver manual operativo).
