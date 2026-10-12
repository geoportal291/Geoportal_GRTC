# Proctor A/B/C — contrato de comparación provisional (paso 1)

Fecha: 12/10/2026. Estado: **provisional, sujeto a decisión y aceptación del laboratorio**. Este documento no sustituye MTC E 115 ni certifica paridad con el libro institucional original.

## Una sola medición, tres salidas

Para comparar **web, Excel individual y maestro**, usar una misma copia anonimizada y completa de `datos_formulario` con cuatro probetas, los retenidos acumulados en N.º 4, 3/8 y 3/4, el método **guardado explícitamente** (`A`, `B`, `C` o `Automatico`), identificación/calibración del molde, diámetro y altura reales, golpes/capa, número de capas, peso del martillo y cápsulas con sus masas.

No completar ausencias mediante diámetros, volúmenes, golpes, humedades, densidades o métodos predeterminados. Registrar `config_calculos` y `config_tabla` **efectivamente vigentes** para ese tipo de ensayo: los cálculos físicos de la web proceden de la configuración almacenada en la base de datos, no sólo del código JavaScript versionado.

En cada probeta se deben confrontar los siguientes campos con unidades explícitas:

| Magnitud | Regla de comparación (sujeta a aceptación) |
|---|---|
| Volumen `V` (cm³) | `ROUND(π × diámetro_cm² × altura_cm / 4, 1)` con dimensiones medidas; nunca `2124` por omisión |
| Masa húmeda (g) | Masa molde + suelo húmedo menos masa del molde vacío, ambas medidas |
| Agua (g) | Masa cápsula + suelo húmedo menos masa cápsula + suelo seco |
| Suelo seco (g) | Masa cápsula + suelo seco menos tara de cápsula |
| Humedad `w` (%) | `100 × masa_agua / masa_suelo_seco`, sólo con masas físicas coherentes |
| Densidad húmeda (g/cm³) | `masa_suelo_húmedo / V` |
| Densidad seca (g/cm³) | `densidad_húmeda / (1+w/100)` |

## Ajuste para las pruebas técnicas actuales

La propuesta temporal iguala el cálculo reproducible de las salidas, **sin afirmar que sea el ajuste aprobado por el laboratorio**:

1. Exigir cuatro parejas distintas de humedad `w` y densidad seca `ρd` válidas y coherentes; no usar un respaldo cuadrático con muestras incompletas.
2. Obtener el único polinomio cúbico que pasa por los cuatro puntos (`LINEST` cúbico en Excel, coeficientes equivalentes por interpolación en maestro y cálculo JS).
3. Evaluar exactamente **201 nodos**, `i=0..200`, desde `min(w)−0.05×rango` hasta `max(w)+0.05×rango`; seleccionar el **primer** nodo con densidad máxima. Las líneas de los gráficos pueden contener menos puntos sólo como visualización.
4. No publicar MDS/OCH si el máximo no está estrictamente entre las **humedades efectivamente medidas**, si hay puntos repetidos/inválidos o si el máximo se ubica en el extremo de la malla. No extrapolar un óptimo como si estuviera medido.
5. Distinguir las celdas vacías debidas a datos incompletos de una medición numérica de cero; registrar aviso verificable.

**Umbral 3/4 exacto 30%:** queda en **revisión**. La web y el maestro no asignan procedimiento con retenido exactamente igual a 30%; por encima de 30% lo rechazan. Ninguna de las salidas debe convertirlo silenciosamente en A/B/C hasta recibir interpretación y aprobación escrita del laboratorio, incluido cómo se aplica MTC E 115 §2.2 frente a §2.3.3.5.

## Criterios de cierre que el laboratorio debe firmar

La tolerancia aún **no está acordada**. Como punto de partida para evaluación —no como criterio ya aprobado— comparar por probeta `V` a 0.1 cm³, `w` a 0.01 punto porcentual y `ρd` a 0.001 g/cm³; evaluar MDS con diferencia máxima de 0.001 g/cm³ y OCH de 0.05 punto porcentual, registrando reglas de redondeo. Estas tolerancias pueden resultar insuficientes o demasiado estrictas y deben ajustarse según instrumental y formato oficial.

El laboratorio debe decidir por escrito: ajuste cúbico versus otro ajuste, número mínimo de probetas, regla de elección del máximo, validez de extremos/curvas monótonas, uso o prohibición de extrapolación, tratamiento del retenido 3/4 igual al 30%, tolerancias de humedad/densidad/MDS/OCH y versión del formato institucional que se tomará como referencia.

## Pruebas necesarias y límites de evidencia

Casos requeridos: método A/B/C automático y C explícito, 3/4 = 29.999/30/30.001%, retenidos −1/101%, gradación incoherente, falta de dimensiones, masas negativas/invertidas, cápsula incompleta, humedad duplicada, menos de cuatro probetas, curva monótona, descarga antes y después de Guardar, entradas planas/anidadas y descarga por tramo/proyecto. Comparar celdas físicas, coeficientes, 201 nodos, MDS/OCH y presencia/ausencia de avisos.

**Bloqueante confirmado al iniciar paso 1:** `backend/templates/informe_proctor.xlsm` descargable del backend Fly v13 todavía contiene `IF(N($I$17)>0,$I$17,2124)` en la fila de volumen, aunque el constructor fuente `construir_proctor.py` ya había sustituido ese valor supuesto por vacío. Por tanto **el informe individual publicado NO pasa el contrato**, y no debe darse por cerrada la paridad ni usar ese volumen supuesto como evidencia de laboratorio. El paso 2 consiste en regenerar, probar en Excel nativo y sustituir esa plantilla.

Las pruebas sintéticas del motor web y maestro no sustituyen la comparación con datos reales, fórmulas dinámicas vigentes ni la aceptación del laboratorio. No modificar datos históricos ni publicar cambios del visor 3D/mapas dentro de este cierre.

## Resultado de la implementación técnica local del paso 1

En código local, el motor web, el maestro y el **constructor fuente** del informe individual ya imponen el criterio provisional de cuatro mediciones válidas, malla cúbica de 201 nodos y ausencia de MDS/OCH sin pico interior. No se ha publicado esta fase y no se ha reemplazado el XLSM binario descargable.

Pruebas ejecutadas con datos **sintéticos** comunes (humedades `[6,8,10,12]` %, densidades secas `[1.72,1.82,1.90,1.84]` g/cm³):

| Implementación probada | Resultado MDS (g/cm³) | OCH (%) | Evidencia |
|---|---:|---:|---|
| Motor web `proctorMtc` | ≈ 1.903 | 10.386 | Jest `proctorABC.test.js` + `proctorParidad.test.js` (24 pruebas aprobadas) |
| Maestro Proctor ABC, métodos A/B/C/C | 1.90300–1.90302 | 10.386 | `probar_maestro_proctor_abc.py --excel`, apertura/recalculo Excel COM, ZIP/VBA intactos |
| Constructor Excel individual PRE-VBA, métodos A/B/C | 1.90304 | 10.3860 | `PROCTOR_TEST_EXCEL=1; python -m unittest scripts/xlsm_builder/test_construir_proctor.py -v` (4/4 aprobadas en XLSX temporal) |

La diferencia máxima observada en MDS entre los dos Excel de prueba fue aproximadamente **0.00004 g/cm³** para A/B y **0.00002 g/cm³** para C; requiere comparación con datos reales y aceptación de tolerancias. También aprobaron las guardas para datos incompletos, 3/4 = 30%, retenidos inválidos, cápsulas/masas incoherentes y curvas monótonas; no son una comprobación del Excel institucional ya publicado.

La decisión del laboratorio sigue abierta para **método de ajuste**, **tolerancias** y **frontera exacta de 30%**. La próxima fase es regenerar y validar el **XLSM individual final con macros, formato e impresión**, reemplazar con control de versión su plantilla descargable y verificar el mismo ensayo real en las tres rutas.
