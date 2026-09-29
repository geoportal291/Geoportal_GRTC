# GUÍA DE USO — MÓDULO DE MECÁNICA DE SUELOS DEL GEOPORTAL GRTC

Manual para el laboratorio y campo. Para alguien que **ya usa el geoportal**:
aquí se explica cómo aprovechar el módulo de ensayos — capturar, revisar
cálculos y descargar los informes — sin usar el Excel original. Quien necesite
seguir en Excel podrá hacerlo: los informes descargados conservan las
**fórmulas vivas y las macros** del formato MTC.

---

## 1. ANTES DE EMPEZAR: ENTRAR AL MÓDULO

Aunque ya conoces el geoportal, repasa el acceso:

1. Abre el navegador **Chrome** o **Edge** (actualizado).
2. Entra a la dirección del geoportal:
   `https://geoportal-frontend-setiembre-cied-ei86.fly.dev`
3. Inicia sesión con tu **usuario y contraseña** (los asigna el administrador).
4. En el menú lateral, entra a **Mecánica de Suelos**.
5. Ya dentro, ubica las secciones con el mapa del punto 2.

**Además, para los informes Excel**: Excel instalado en Windows (2016 o
superior) con permiso para ejecutar **macros**. La primera vez que abras un
informe:
- Excel mostrará una barra amarilla: clic en **Habilitar edición**.
- Luego clic en **Habilitar contenido** (permite las macros).
- Si Excel avisa "ubicación no confiable": ejecutar una sola vez el script
  `scripts/habilitar_macros_confianza.ps1` del proyecto (agrega tu carpeta de
  Descargas como ubicación confiable de Excel).

---

## 2. LA IDEA EN 30 SEGUNDOS

Antes: se llenaba el Excel del Ing, las fórmulas calculaban y se imprimía.

Ahora:
1. Se captura el ensayo **en la web** (mismas columnas que el Excel).
2. La web **calcula todo sola** y en vivo (% pasa, Cu/Cc, LL, IP, MDS/OCH, CBR…).
3. Si se quiere el papel de siempre, se descarga el **Informe Excel (.xlsm)**
   idéntico al formato MTC, con las fórmulas y el botón ACTUALIZAR REPORTE.

Los ensayos quedan guardados en una base central: todos ven la misma
información, con historial y sin archivos volando por WhatsApp.

---

## 3. DÓNDE ESTÁ CADA COSA (MAPA DEL MÓDULO)

| Sección | Para qué sirve |
|---|---|
| **Ensayos → Ensayos por Tramo** | Panel general de todos los ensayos del tramo, con botón **Recalcular** |
| **Ensayos → Ensayos por Cantera** | Lo mismo, para muestras de cantera |
| **Recolección de Datos → Gestor de Tramos** | La ruta "de campo": tramo → progresiva → calicata → estrato → ensayos |
| **Detalle de ensayo** | Formulario + Resultados + Gráficos + botones de descarga |
| **Estrato (tarjeta del estrato)** | Botones de **Clasificar** y **Ficha Excel** |
| **Perfil estratigráfico** | Vista del perfil del tramo y botón de **exportación DXF** |

---

## 4. FLUJO DE TRABAJO RECOMENDADO

```
Muestra de campo (calicata/cantera)
        │
        ▼
1. Registrar estrato (profundidad, descripción)   [Gestor de Tramos]
        │
        ▼
2. Crear ensayos del estrato y capturar pesadas    [web, formulario dinámico]
        │
        ▼
3. Revisar Resultados y Gráficos (se calculan solos)
        │
        ▼
4. Clasificar el estrato (SUCS / AASHTO)           [botón del estrato]
        │
        ▼
5. Entregables: Informe Excel · Ficha de Calicata · Perfil DXF · PDF
```

---

## 5. CAPTURAR UN ENSAYO (PASO A PASO)

1. Ir a **Recolección de Datos → Gestor de Tramos** y abrir el tramo.
2. Entrar a la **progresiva** (ej. 33+000) y a la **calicata** (ej. C-67).
3. En el estrato correspondiente (ej. Afirmado, 0.00–0.20 m), pulsar el botón
   de **nuevo ensayo** y elegir el **tipo** de la lista.
4. Se abre el formulario con las columnas exactas del ensayo. Llenar las
   **pesadas / lecturas** tal cual salen del laboratorio.
   - Los campos calculados (grises) **no se tipean**: se llenan solos.
5. Abrir la pestaña **Resultados Calculados** para verificar, y **Gráficos**
   para ver las curvas.
6. Pulsar **Actualizar Ensayo** (botón verde de abajo). Listo: quedó guardado
   en la base central.

> **Ojo**: si te equivocas, vuelve a editar y guardar de nuevo; siempre se
> puede corregir. El estado del ensayo (Pendiente / En Progreso / Completado /
> Aprobado / Rechazado) se cambia en el panel "Información General" con el
> desplegable.

### 5.1 Qué se captura en cada ensayo y qué entrega

| Ensayo | Qué capturas | Qué calcula el sistema |
|---|---|---|
| **Granulometría** (MTC E 107) | Peso retenido por tamiz (de 3" al N°200 y fondo) y taras | % retenido y % pasa, TMN, D10/D30/D60, **Cu y Cc**, curva semi-log |
| **Límites de Consistencia** (E 110/111) | Por punto: N° de golpes (15–40) y pesadas (cápsula, húmedo, seco). Para LP: pesadas del rollo | Humedades, **LL por regresión a 25 golpes ×0.996**, LP, **IP**, carta de plasticidad |
| **Proctor** (E 115) | Por molde: pesada molde+suelo y pesadas de humedad (4 puntos ideal) | Pisos volumétricos, curva, **MDS y OCH**; con 4 puntos usa la **cúbica MTC**, con 3 la parábola |
| **CBR** | Penetración vs lectura del anillo por molde, y datos de hinchamiento si aplica | Curva de esfuerzo, **CBR a 2.5 y 5.0 mm** con corrección, selección del valor de diseño |
| **Gravedad Específica** | Picnómetro (M-1/M-2): peso suelo, picnómetro+agua, picnómetro+agua+suelo, temperatura | **GE** con corrección por factor de temperatura (4 decimales) |
| **Equivalente de Arena** | Lectura inicial, tras sacudida y tras irrigación (3 series) | **EA (%)** promediando solo lecturas válidas |
| **Abrasión Los Ángeles** | Peso inicial de la muestra y peso retenido tras las 500 vueltas | **% de desgaste** |

### 5.2 Detalles que conviene saber

- **D10 (y Cu/Cc) pueden quedar vacíos**: si el % que pasa nunca cruza el
  10 %, ese diámetro no existe en el suelo — no es un error del sistema.
- **LL solo con 2+ puntos** de golpes; con un punto no hay regresión.
- La **carta de plasticidad** dibuja la línea A, la línea U y el punto de tu
  muestra (LL vs IP) — sirve para validar visualmente el resultado.

---

## 6. LOS TRES ENTREGABLES (Y EL PDF)

### 6.1 Informe Excel (.xlsm) — el reemplazo del libro del Ing
1. Abrir el ensayo y pulsar **Informe Excel** (botón verde).
2. Se descarga un `.xlsm` con el **mismo formato MTC** de siempre, ya llenado
   con los datos de la web y firmado digitalmente.
3. Abrirlo en Excel → habilitar edición y macros.
4. El botón **ACTUALIZAR REPORTE** (macro) regenera tablas y curvas.
   Las fórmulas del libro siguen **vivas**: el laboratorio puede seguir
   trabajando ahí si lo necesita.

Disponible para los 7 tipos de ensayo.

### 6.2 Ficha de Calicata (Excel) — resumen por estrato
1. Ir al **estrato** y pulsar **Ficha Excel**.
2. Entrega una lámina A4 con: humedad natural, límites (LL/LP/IP),
   clasificación **SUCS y AASHTO**, MDS/OCH del proctor, CBR de diseño y
   **correlaciones de CBR** (IG, CBR por densidad y CBR'' = 4250/(LL−IP)),
   igual que la hoja "Res" del Excel original.
3. Si al estrato le falta algún ensayo, la ficha pone "—" en ese dato sin
   romperse.

### 6.3 Perfil estratigráfico en DXF (para AutoCAD)
1. Abrir la vista del **perfil** del tramo.
2. Pulsar el botón de **exportar DXF**.
3. Descarga un `.dxf` a escala (1 m = 100 unidades) con los estratos y sus
   **franjas por símbolo SUCS** (GW-GM = gravilla + ANSI31, etc.) y capas
   nombradas `EST_<SIMBOLO>`. Se abre directo en AutoCAD/BricsCAD.

> Los símbolos del perfil salen de la clasificación SUCS del estrato: si un
> estrato no está clasificado, la franja va genérica. Primero clasifica
> (punto 7).

### 6.4 PDF del ensayo
Botón **Exportar Informe** (rojo) en el ensayo: abre la vista imprimible y de
ahí se guarda como PDF (Ctrl+P → Guardar como PDF).

---

## 7. CLASIFICAR UN ESTRATO (SUCS / AASHTO)

**Requisito**: que el estrato tenga su **granulometría** y sus **límites**
capturados (el clasificador cruza ambos, como el VBA del Ing).

1. Ir al estrato y pulsar el botón **Clasificar** (icono de lupa).
2. El sistema calcula y guarda:
   - **SUCS** (ASTM D2487) con símbolo simple o doble (ej. GP-GM),
   - **AASHTO** (M 145) con índice de grupo (ej. A-1-a (0)),
   - **equipo de compactación sugerido** según el grupo,
   - descripción geotécnica breve.
3. Cada vez que se guarden ensayos del estrato, la clasificación **se
   actualiza sola**; el botón sirve para forzarla cuando quieras.

---

## 8. RECALCULAR EN LOTE (PANEL GENERAL)

En **Ensayos por Tramo** existe el botón **Recalcular**: vuelve a ejecutar las
fórmulas actuales sobre **todos** los ensayos del tramo y actualiza sus
resultados guardados.

- **Cuándo usarlo**: solo después de que se mejore/corrija una fórmula del
  sistema (el administrador avisará). El uso normal **no** lo requiere,
  porque los cálculos se hacen en vivo al capturar.
- Muestra barra de progreso y tiempo estimado; se puede **cancelar**.

---

## 9. PROBLEMAS FRECUENTES (FAQ)

| Síntoma | Causa y solución |
|---|---|
| El informe Excel se descarga pero Excel muestra advertencias | Habilitar edición → habilitar contenido (macros). Si insiste, correr `scripts/habilitar_macros_confianza.ps1` una sola vez |
| El botón ACTUALIZAR REPORTE no hace nada | Las macros están bloqueadas: habilitar contenido y reabrir |
| D10 sale vacío en granulometría | No es error: ese suelo no cruza el 10 % que pasa (D10 inexistente) |
| El gráfico no aparece | Faltan datos mínimos del ensayo (ej. LL con un solo punto). Completa las pesadas |
| La clasificación del estrato sale "SD" (sin dato) | Al estrato le falta granulometría o límites: captúralos y reclasifica |
| Cambié una pesada y el resultado no cambió | Verifica haber pulsado fuera del campo (para que recalcule) y luego **Actualizar Ensayo** |
| Un ensayo no aparece en el panel | Revisa estar en el tramo/cantera correctos y que el ensayo esté guardado |

---

## 10. GLOSARIO RÁPIDO

- **LL / LP / IP**: Límite Líquido / Límite Plástico / Índice de Plasticidad.
- **Cu, Cc**: coeficientes de uniformidad y de curvatura (gradación, E 107).
- **TMN**: tamaño máximo nominal del agregado.
- **MDS / OCH**: máxima densidad seca y óptima humedad de compactación (E 115).
- **CBR**: California Bearing Ratio, capacidad de soporte.
- **GE**: gravedad específica de los finos.
- **EA**: equivalente de arena (limpieza de finos).
- **SUCS / AASHTO**: los dos sistemas de clasificación de suelos.
- **GI**: índice de grupo de AASHTO.

---

*Guía generada a partir del módulo implementado en el geoportal. Los informes
replican los formatos oficiales MTC del Ing Erick; los libros .xlsm descargados
mantienen macros y fórmulas para continuar el flujo en Excel.*
