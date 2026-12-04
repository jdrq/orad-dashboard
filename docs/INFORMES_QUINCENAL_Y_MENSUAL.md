# Informes quincenal y mensual (formato GORE)

Son **dos informes al mes**:

| Informe | Datos | Cuándo prepararlo |
|---|---|---|
| **Quincenal** | del 1 al 15 del mes | el día 16 |
| **Mensual** | del 1 al último día del mes | el día 1 del mes siguiente |

> Los días 1 el cierre del mes anterior es **provisional** hasta ~3 días hábiles después (el MEF puede reclasificar). El programa lo avisa y el informe lo declara en el texto. Lo ideal es revisar/firmar el mensual a partir del día 4–5.

## Cómo generarlos (en tu PC, sin subir nada a GitHub)
Desde la carpeta del proyecto, en PowerShell o con doble clic en `generar_reporte.bat`:

```powershell
generar_reporte.bat                      # el último periodo completo, según la fecha de hoy
generar_reporte.bat --mensual 2026-11    # todo noviembre (1 al 30)
generar_reporte.bat --quincena 2026-11   # primera quincena de noviembre (1 al 15)
```
(`generar_reporte.bat` primero hace `git pull` para traer los datos más recientes que la nube ya actualizó.)

Crea en `reportes/` (carpeta que **no se sube a Git**, porque el repositorio es público) dos Word editables:
1. `informe_<quincenal|mensual>_<desde>_a_<hasta>.docx`: informe de 2 páginas en el estilo de documentos del Gobierno Regional (membrete con escudo, lema del año, lugar y fecha, número, destinatario con cargo, ASUNTO, REFERENCIA, párrafos con cifras, "Atentamente;", espacio de firma, paginación n/N). Los textos del quincenal y del mensual son distintos; el mensual además compara con el mes anterior.
2. `anexo_tecnico_<…>.docx`: tablas y gráfico (por unidad ejecutora, fuente, función, proyectos, alertas).

Son **borradores**: el número de documento y la firma quedan en blanco para completarlos tú; el programa nunca simula una firma digital. El correo lo envías tú manualmente.

## Datos del destinatario y remitente
Se guardan una sola vez en `reportes/datos_firma.json` (en tu PC, no se sube a Git):

```json
{
  "tipo": "INFORME",
  "numero": "______-2026-GR.LAMB/ORAD",
  "para": "NOMBRE DEL DESTINATARIO",
  "cargo_para": "CARGO DEL DESTINATARIO",
  "de": "NOMBRE DEL REMITENTE",
  "cargo_de": "CARGO DEL REMITENTE"
}
```
Opcionales: `area_emisora`, `lema` (cambia cada año), `lugar` y `referencias` (lista de normas). Los valores por defecto del lema y de las referencias son los de 2026.

## Criterios de redacción (para validar con la jefatura)
- La calificación del avance ("críticamente bajo", "por debajo de lo esperado", "acorde", "por encima") compara el avance con el **% del año transcurrido** (referencia lineal de seguimiento, no normativa): brecha de 15 puntos o más = críticamente bajo; 5 a 15 = por debajo; menos de 5 = acorde.
- La unidad ejecutora de "menor avance" solo considera unidades con PIM de al menos 1 % del Pliego.
- Las cifras son del Pliego 452, consulta "Ejecución del Gasto", filtro **solo proyectos**.
