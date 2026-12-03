# Manual de operación — Dashboard ORAD (1 página)

**Qué es:** tablero web de ejecución presupuestal del Pliego 452 (GORE Lambayeque) que se actualiza solo todos los días con datos de Consulta Amigable del MEF.
**Dónde verlo:** https://jdrq.github.io/orad-dashboard/ · **Responsable técnico:** Juan David Reyes Quintana (ORAD).

## 1. Qué hace cada día (sin intervención)
1. 07:07 y 12:07 (hora Lima) un disparador externo (cron-job.org) inicia la corrida en GitHub.
2. Se descargan 17 archivos del MEF y solo se publican si están completos (17/17) y son de hoy.
3. Se comprueba que la web ya muestra los datos nuevos; se recalculan alertas, cierres y resumen.
4. A las 13:37 una **vigilancia** independiente revisa que la última actualización sea reciente. Si no lo es, relanza la corrida; si pasan más de 26 horas, queda en rojo y GitHub envía un correo.

## 2. Cómo leer el aviso de estado (franja superior de la página)
| Color / texto | Significado | Qué hacer |
|---|---|---|
| ✔ verde "Datos verificados" | Actualizado en las últimas 30 h | Nada |
| ⚠ ámbar "con alertas de calidad" | Datos válidos, pero algún control encontró algo raro (ej. un monto de una municipalidad) | Revisar el detalle; suele ser un dato del propio MEF |
| ⚠ ámbar "con retraso" (30–54 h) | Falló la última corrida | Ver sección 3 |
| ✖ rojo "sin actualizar" (>54 h) | Hace días que no se actualiza | Ver sección 3 |

## 3. Si no se actualiza
1. Entrar a GitHub → repositorio `orad-dashboard` → pestaña **Actions**.
2. Abrir la última corrida "Actualización diaria MEF". Si está en rojo, abrir el paso que falló; el motivo también queda en `data/ultimo_intento.json` (causa: `mef`, `tiempo`, `validacion` o `proceso`).
3. Causas típicas: el portal del MEF no respondió (se reintenta solo al día siguiente o con **Run workflow**), o el MEF cambió su página (hay que ajustar `scripts/descargar_xls_mef.py`).
4. Para forzar una corrida: Actions → "Actualización diaria MEF" → **Run workflow** → rama `main`.
5. Si Actions no corre en absoluto, revisar que el disparador de cron-job.org esté activo y que su token no haya vencido (**vence el 22/02/2027**).

## 4. Calendario de tareas
| Cuándo | Qué | Cómo |
|---|---|---|
| Inicio de mes | Cierre automático del mes anterior (queda **provisional** 3 días hábiles) | Automático |
| ~3 días hábiles después | Se confirma el cierre (el MEF puede reclasificar montos) | Automático |
| **Enero** | El cierre de diciembre **no** es automático y hay que subir el año en `data/config.js` (de 2026 a 2027) solo **después** de confirmar diciembre (≈ 8 de enero) | Manual, con lista de verificación |
| Días 1 y 16 | Informe quincenal en formato GORE (borrador Word). Se puede enviar solo por correo si está activado | Automático o `generar_reporte.bat`; ver `docs/CORREO_REPORTE.md` |
| Antes del 22/02/2027 | Renovar token de cron-job.org | Manual |

## 5. Qué significan las alertas de ejecución (`data/alertas.md`)
A1 avance de una unidad ejecutora bajo el del Pliego · A2 sin nuevo devengado · A3 certificación baja (desde octubre) · A4 proyecto grande sin ningún devengado · A5 proyecto grande detenido. **Los umbrales son propuestos y están pendientes de validación con la jefatura.**

## 6. Reglas para no romper nada
- No editar a mano `data/mensual-actual.js`, `data/serie/*.csv` ni `data/*.json` generados: se pisan en cada corrida.
- No subir cambios directo a `main` sin pasar las pruebas (`python -m pytest`).
- Cualquier cambio de código va por rama y Pull Request.
