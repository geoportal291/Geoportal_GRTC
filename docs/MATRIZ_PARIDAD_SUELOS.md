# Matriz de paridad de Mecánica de Suelos

Actualización: 2026-10-12. Esta matriz separa implementación, prueba y equivalencia literal; una plantilla generada no demuestra ejecución de VBA en Excel. Backend `59ac47c` y frontend `0109871` están publicados; las configuraciones 054 y 055 se aplicaron con respaldo durable e idempotencia verificada. La aceptación institucional y los pendientes del maestro siguen abiertos.

## Referencias originales verificadas

- `P_ESTR_SAN PABLO V3.2 - MOFICADO FINAL.xlsm`: 15 hojas, 70 componentes ZIP; es el libro de perfiles, no reúne por sí solo los formatos de todos los ensayos.
- `FORMATO MTC rev30  vD (V2 (SAN PABLO).xlsm`: 61 hojas, 419 componentes ZIP. Contiene formatos, tablas de captura/almacenamiento, clasificación y variantes de ensayos.
- Se revisaron los originales en Descargas y los análisis locales `_analisis_xlsm`. La copia `.fixed.xlsm` no se usa como referencia original.

## Matriz funcional

| Familia original | Datos y flujo de plataforma | Estado comprobado | Criterio pendiente de aceptación |
|---|---|---|---|
| TRAMO, BD_PR, BD_, BD_t, BD_ENS | Proyecto, tramo, progresiva, calicata, estratos, catálogo de ensayos | Existen servicios y formularios web | Comprobar codificación unívoca con más de un tramo y profundidad/estratos |
| GR_DB, BD_GR, F_GR, GR_Form22, Granulometría | Datos crudos de tamices y peso; porcentajes, curva, Cu/Cc | Plantilla e informe individual existentes | Casos referencia idénticos y formatos comparados visualmente |
| LL_DB, HUM_DB, BD_LA_2, BD_HU_2, F_LA/F_HU | Humedades, límite líquido/plástico/IP | Fórmulas y plantillas existentes | NP, muestras incompletas y corrección de LL en todas las salidas |
| PR_DE_BD, PR_HU_BD, BD_PR_2, F_PR/Proctor2 | Proctor y método ABC | Procedimiento web individual verificado; **maestro ABC en fichas independientes por ensayo** con captura validada, cálculos y curvas vivas. Prueba sintética Excel nativo aprobada el 12/10/2026 (detalles al final) | No se ha demostrado equivalencia editorial/numérica literal con F_PR ni con la grilla cúbica extendida del informe individual; pendiente aceptación con muestras reales y formato oficial |
| CBR_BD, BD_CBR_2, CBR_CO_*_BD, F_CBR/Cbr_FORM/Cbr_A25/Anillo/Inalterado | Penetración, expansión y CBR | Estándar existente; variantes web V1 publicadas con capturas separadas y calibración explícita; 055 aplicada con respaldo | Informe individual Excel dedicado y aceptación real; A25 usa calibración cuadrática certificada, no la rama histórica defectuosa |
| Ge_DB/Pe_DB, GePE_Form/GePU_FORM, EA, Abrasión | GE, equivalente de arena, abrasión | Plantillas existentes | Equivalencia numérica y editorial con referencias |
| Cono arena | Calibración, humedad, densidades y compactación | Plantilla nueva `informe_cono_arena.xlsm`, 18 rutas _MAPA | Aceptación de estilo institucional y ejecución en Excel |
| For. Campo LWD | Parámetros reales del equipo y 5 deflexiones | Plantilla nueva `informe_lwd.xlsm`, 14 rutas _MAPA | Confirmar tensión/equipo por certificado; prueba con mediciones de campo |
| Res / Resumen | Ficha por estrato, calicata completa, fotos | Vista web y Excel consolidado implementados; impresión PDF del navegador disponible | Verificar todos los estratos, fotografías y presentación con un proyecto real |
| CONTROL_GENERACION, TEXTO, DIBUJAR POLILINEAS, PE_PRINT/PE_PRINT2 | Perfil y exportación DXF | Workers perfil Excel/DXF existentes | Comparar simbología, cotas, escala, zonas y paginación |
| UserForms / botones / impresiones | Captura, revisión y descargas dentro Geoportal | Funciones parcialmente reemplazadas web | Matriz de equivalentes de cada comando VBA y lotes |
| Libro maestro único autónomo | Unir ensayos y perfil conservando cálculo/objetos | Worker y mapeos, CBR y Proctor ABC de alcance limitado verificados con ZIP/VBA y recálculo nativo sintético | Aceptación institucional, casos reales Proctor, impresión, comparación de fórmulas originales, VBA en ejecución y publicación pendientes |

## Aplicación controlada de las migraciones 054 y 055

`backend/scripts/aplicar_proctor_054.js` abre conexión únicamente con `--apply`; exige `DATABASE_URL` en el entorno y `--backup-dir` explícito. Bloquea la fila Proctor, respalda su configuración completa en JSON exclusivo antes de modificarla, aplica la 054 y verifica gate, campos y grupo sin duplicados y eliminación de la fórmula obsoleta. Reaplica dentro de la misma transacción para comprobar idempotencia; sólo entonces confirma. Ante un fallo revierte y conserva el respaldo. No cambia ni recalcula ensayos existentes.

El argumento `--migration 055` utiliza el mismo flujo para CBR, con selección restringida a 054/055. Verifica que ya exista exactamente un selector de variante y que, después de aplicar, contenga Estándar, Anillo, Inalterada y A25 con marcador de procedimiento activo. Sin selector previo revierte antes de ejecutar la migración. Las seis pruebas del helper aprobaron; las dos pruebas de despacho confirman bloqueo del informe individual estándar para variantes mientras su formato específico esté pendiente.

Se verificó el modo sin conexión y siete pruebas aisladas del helper, incluidas respaldo sin UPDATE, verificación de hash y reversión. El orquestador confirmó después la aplicación remota de 054 y 055 el 12 de octubre, aproximadamente a las 09:27, con respaldo durable descargado y hashes comprobados. No se modificaron ni recalcularon ensayos históricos. Esto no constituye aceptación final del módulo ni paridad completa con los libros originales.

## Pruebas nuevas de informes de campo

Las fórmulas se recalcularon con Artifact Tool sobre bases desechables. Se revisaron imágenes de ambas hojas; originales y VBA originales no se ejecutaron ni modificaron.

- Cono: frasco antes 8000 g, cono 1000 g, después 4000 g; molde vacío 1000 g y lleno 2500 g, volumen 1000 cm³; suelo 4180 g; tara 20 g, húmedo 130 g, seco 120 g; MDS 2 g/cm³. Resultado: arena 1.5 g/cm³, hueco 2000 cm³, densidad húmeda 2.09, humedad 10%, densidad seca 1.9 y compactación **95%**. Cambiar volumen del molde a cero deja resultado vacío.
- LWD: radio 150 mm, tensión 0.717 MPa, deflexiones 1 y 2 mm; cero, negativa y ausente no cuentan. Evd 161.325 y 80.6625 MPa; promedio **120.99375 MPa**, 2 mediciones válidas. Esto verifica equivalencia con ecuación configurada, no certifica parámetros físicos del equipo.
- Las plantillas incorporan el proyecto VBA institucional existente sin Excel COM. Falta validar eventos y acciones VBA en Microsoft Excel; preservar el binario no demuestra su ejecución.

Divergencia de bordes: la configuración web de la migración 053 devuelve **0** para varios denominadores inválidos; las plantillas dejan esos resultados vacíos para distinguir ausencia de resultado. La fórmula web LWD tampoco exige radio positivo, mientras la plantilla sí. Los resultados válidos probados coinciden, pero todavía no existe paridad en datos inválidos. Debe alinearse la validación web con el criterio aprobado del laboratorio; no se altera aquí SQL ni configuración persistida.

El estilo de las plantillas nuevas sigue los informes institucionales ya existentes. No se ha demostrado equivalencia literal de cada celda del formato original de campo ni ejecución VBA; esos puntos quedan en aceptación.

## Enlaces externos y restricciones del maestro

| Libro/enlace | Destino original | Dependencias observadas | Acción necesaria |
|---|---|---|---|
| Perfil [1] | `FORMATO MTC rev28  vD (V2 (SAN PABLO).xlsm` | `BD_PR!A2:A16 = [1]TRAMO!$J$1 & (1000000+Dfila)` | Sustituir por TRAMO interno usando codificación validada; versión referenciada no es rev30 disponible |
| MTC [1] | `\\Cad1\My Documents\javier\asfalto\produccion agregados\produccion agregados\91-0494-EMSR-03-000022.xls` | Nombres locales AAAA y QW de GR_Form22; referencias externas ya rotas | Identificar uso activo y reemplazar por fuente local; no recuperar datos por suposición |
| MTC [2] | `\\Denise\JULIOMD\Marcona\BASE GRANULAR PATRON.xls` | Caras/CM → BGA!H9, MORA/S → BGA!H13; chart5 apunta a Granulometría (2)!#REF! | Revisar función de parámetros y reparar gráfico con series validadas |
| MTC [3] | `A:\Laboratorio\Calicatas de Pistas\GRANULOMETRIA.xls` | CC, CU, IP, Ll, N_10/N_200/N_40 locales en GR_Form22 → SUCS | Derivables de cálculos web, pero mapear celda/datos exactos antes de internalizar |
| MTC [4] | `A:\Mis documentos\ENSAYOS\CBR\MOLDE CBR FINOS.xlt` | MOLDECBR → DATOS!J2:N58 | Validar tabla de moldes y calibraciones; esos parámetros no se deben inventar |

Se detectaron **420 nombres definidos con #REF!** en el MTC original. Son defectos previos del archivo y requieren distinguir nombres activos de residuos históricos; contar todos como funciones pendientes sería engañoso. No se encontraron referencias `[1]`–`[4]` directas en las fórmulas de las celdas MTC inspeccionadas; sí nombres definidos y series de gráfico. También deben revisarse macros y fórmulas de nombres antes de descartar su uso.

Ambos originales contienen dibujos VML, controles y relaciones externas. Un guardado general con openpyxl puede perder componentes no soportados. Para conservar formato y objetos exactamente se propone **edición quirúrgica XML/ZIP**: copiar las partes originales, cambiar únicamente celdas de entrada ya mapeadas y propiedades de recálculo, conservar el resto con hash idéntico y verificar relaciones. No basta añadir `_DATOS` si las fórmulas originales no la consultan.

Integrar dos libros en un solo `.xlsm` requiere mapear nombres repetidos (`TRAMO`, `BD_PR`), estilos, sharedStrings, dibujos, relaciones, nombres locales y fórmulas, además de conciliar **dos proyectos VBA**. VBA no puede fusionarse pegando dos `vbaProject.bin`: el paquete acepta uno. La compilación de fichas y el ZIP de informes son entregables complementarios; no se presentan como el maestro solicitado.

Decisión confirmada: MTC 61 hojas principal con las 15 hojas de perfiles incorporadas. La plantilla integrada conserva un proyecto VBA conciliado; preservar sus bytes no demuestra la ejecución de cada botón.

## Cierre incremental del maestro (06/10/2026)

El worker modifica XML/ZIP, no guarda el libro con openpyxl. Vacía entradas de ejemplo antes de inyectar el alcance seleccionado, respeta fórmulas y elimina cachés de resultados de celdas para exigir recálculo. Se conserva byte a byte el VBA, los dibujos y los medios de la plantilla integrada. Las cachés propias de gráficos originales no se garantizan actualizadas en visores que no recalculan Excel.

- CBR estándar: tres moldes, compactación, humedad, absorción, expansión y nueve penetraciones por molde mapeadas a columnas auténticas de `CBR_BD`; parámetros de anillo, área del pistón, disco y cargas patrón por muestra. El término independiente del anillo es cero, como en el original y en la ecuación multiplicativa web; no se reutiliza una calibración del proyecto de ejemplo.
- Proctor: volumen vivo calculado desde diámetro y altura reales; si faltan, queda vacío con aviso, sin recuperar moldes históricos. Se repararon referencias activas rotas de cápsulas en `F_PR`.
- Límites: incluye humedad natural de `tables.humedad_natural.1/2`. El índice tiene una fila por estrato compartida por familias. Si existen varias versiones de la misma familia/muestra, se elige fecha y luego id descendentes; las demás se cuentan como omitidas con aviso.
- Cono, LWD, equivalente de arena y abrasión: anexos individuales con datos y fórmulas vivas de sus plantillas institucionales. No equivalen a las macros de captura de cada libro independiente.
- Hoja visible `Avisos Geoportal`: lista completa; respuesta API limita lista a 60 y conserva `total_avisos`, `integrados`, `omitidos` y `tipos_pendientes`.

Reconstrucción reproducible: ejecutar primero `scripts/xlsm_builder/construir_maestro.py` y después `scripts/xlsm_builder/incorporar_anexos_maestro.py` (requiere Excel local, macros deshabilitadas, sin modificar seguridad). El runtime del servidor no necesita Excel. Pruebas: `probar_maestro_worker.py` y `probar_maestro_cbr.py`; opción `--excel` de la segunda compara 14 celdas CBR con original abierto sólo lectura y macros deshabilitadas: prueba aprobada.

Pendientes de paridad: Proctor ABC en maestro no debe declararse resuelto mediante aliases; tablas incompletas conservan avisos. Las variantes CBR cuentan con el alcance V1 descrito más abajo. Faltan pruebas de acciones VBA, todas las series/gráficos tras recálculo, impresión/paginación y equivalencia literal de los nuevos informes de campo. La zona UTM no se infiere y un tramo sin código CU real no se exporta fabricando un código.

El consolidado por calicata implementado es complementario: resumen vinculado a fichas de cada estrato, inventario de ensayos y fotografías locales en directorio permitido. Las imágenes remotas se muestran como referencias con aviso y enlace; no se descargan sin una política de almacenamiento/hosts definida.

## Orden de cierre

1. Integrar y probar descargas cono/LWD y consolidado por calicata con fotos.
2. Conectar ABC al maestro y validar presentación/impresión de las variantes CBR V1.
3. Mapear datos reales hacia tablas crudas originales y resolver dependencias activas.
4. Construir un maestro único conservando objetos, fórmulas y VBA conciliado.
5. Validar en Excel: cambios de datos, recálculo, gráficos, macros, impresión y apertura sin reparación.

## Acceso a entregables y revisión de alcance — 06/10/2026

La descarga del maestro tiene dos entradas en la plataforma: el panel **Entregables · Excel maestro MTC** del dashboard de Suelos prepara el **proyecto completo** seleccionado, y el mismo panel de la vista general de ensayos prepara el **tramo seleccionado**. La exportación tabular “Exportar Todo” permanece separada y no equivale al maestro.

El usuario pulsa **Preparar Excel maestro**. La plataforma genera el libro y muestra el número de calicatas y ensayos incluidos, los registros omitidos y los tipos pendientes comunicados por el generador. Cuando hay avisos, se muestran los primeros y se indica que los restantes están en la hoja de notas del libro. La descarga no empieza automáticamente: se ofrece **Descargar con los avisos indicados**, o **Descargar maestro** cuando no se notifican avisos. **Cancelar** descarta el archivo preparado. Cambiar de proyecto o tramo cancela la preparación anterior y elimina su resultado de la vista.

Los tipos o variantes pendientes —incluidos CBR variantes o Proctor ABC cuando el generador los señale— no deben interpretarse como cálculos completos por estar presentes en el inventario. La ausencia de avisos tampoco certifica equivalencia visual, recálculo ni VBA nativo: esos criterios siguen sujetos a las pruebas de aceptación del maestro.

El backend exige autenticación y acceso al proyecto, comprueba que el tramo pertenezca al proyecto y limita la generación simultánea. Obtiene datos por páginas y produce un archivo temporal; el resumen del generador se transmite con la respuesta. Si ese resumen falta o es inválido, la interfaz no ofrece descargar silenciosamente un libro cuyo alcance no se pueda comprobar. Los archivos temporales se limpian al finalizar la descarga o al fallar la preparación.

Verificación local: **3 pruebas de servicio y 2 pruebas de interfaz aprobadas**, revisión de sintaxis y compilación desde checkout limpio completada por el orquestador. No se ejecutaron consultas de BD en esas pruebas; los accesos y la generación se simularon.

## Estado de despliegue y aceptación — 06/10/2026

El orquestador confirmó el backend de octubre desplegado con la revisión **9f8ca4c**: health responde **200**, las rutas protegidas sin credenciales responden **401**, y el preflight CORS del frontend de octubre responde **204**. Los imports del worker y la comparación remota de hashes de plantillas fueron satisfactorios. Estas verificaciones prueban arranque, autenticación básica, origen autorizado y presencia de los recursos; no prueban todavía la descarga de un proyecto real ni la equivalencia del libro.

Se corrigió el arranque Linux normalizando CRLF de `start.sh` durante la construcción y definiendo LF para scripts en `.gitattributes`. Se añadió exactamente el origen `https://geoportal-frontend-octubre-0b2x.fly.dev` a CORS, conservando los orígenes existentes y rechazando dominios ajenos. No se introdujeron comodines.

**Frontend desplegado**, imagen `01M48VMGW63VTRCKKQ1SR41TNK`. QA remota confirmó HTML **200**, recurso `main.f4a93215.js` con SHA-256 idéntico al artefacto local (`5664663858DA9EDBE524E737482F95C55A2436B7139CADD343A051460CDBD226`), configuración hacia el backend de octubre y presencia del panel de descarga maestro. Backend y frontend completaron el despliegue técnico; esto no equivale a aceptación funcional del flujo completo.

Continúan pendientes de aceptación: completar generación y descarga por proyecto y tramo; variantes CBR y procedimientos ABC señalados como pendientes por el generador; recálculo y ejecución de macros en Microsoft Excel; verificación de fotografías y presentación/impresión del informe consolidado. El 12 de octubre se realizó un recorrido autenticado real, con el bloqueo de codificación documentado abajo. Los ensayos o variantes omitidos se comunican en el resumen previo a descargar y en las notas del maestro. Conservar VBA o verificar hashes no demuestra ejecución de macros ni paridad completa con los originales.

## Cierre técnico verificado del 12 de octubre

El backend de octubre quedó publicado con revisión `4518da5`, imagen `01M4R78SXM07T01037WMQWM4QY`; se verificó health en ambas máquinas. El servicio conserva paginación de 25, límite de 30 MB y exclusión de generaciones concurrentes, y permite hasta 1000 calicatas y 1000 ensayos por separado, conforme a las hojas del maestro. También entrega al worker la ruta absoluta de la plantilla para resolver correctamente la estructura Docker. Cinco pruebas del servicio aprobaron, incluidas fronteras de capacidad y ruta explícita.

El recorrido autenticado del tramo `5676` (Quellouno) superó los errores de límite global y de ubicación de la plantilla. La UI conserva el código vial explícito `104` y el usuario confirmó `CU-104`; el payload lo normaliza a `CU104`, sin derivar códigos del identificador ni modificar registros de la base de datos. La corrección está publicada. La descarga real produjo un maestro de aproximadamente 4.1 MB y 82 hojas, con 867 calicatas, 490 ensayos, dos omisiones de cantera/fuente y 1080 avisos; esos avisos y omisiones deben revisarse, por lo que obtener el archivo no equivale a aceptación final. Seis pruebas del servicio aprobaron.

La incompatibilidad inicial de apertura nativa de los clones CBR quedó resuelta: abren normalmente, sin reparación, con curvas propias y sin cámaras/VML históricos; su alcance verificado se detalla abajo. El informe individual Excel de variantes sigue bloqueado con 422 para impedir producir un formato estándar incorrecto. La web compatible está publicada y 055 aplicada con respaldo. Estos avances no constituyen paridad completa ni aceptación institucional final.

Publicación actual confirmada: backend `59ac47c`, imagen `01M4R86DDQWF64VK80EBF5NNXT`; frontend `0109871`, imagen `01M4R7TY7NPCCBV28RHH57QY98`. Las migraciones 054/055 se aplicaron una sola vez en la base compartida desde la máquina `83d196ef714de8`, con verificación de idempotencia. Sus respaldos JSON están en `.private-backups`, con permisos owner-only y exclusión de Git; hashes de configuración y migración comprobados antes del UPDATE.

Descarga final del libro real completada a las 09:32 America/Lima: `C:/Users/PC/Downloads/Maestro_MTC_Proyecto_24_Tramo_5676 (1).xlsm`, 4 388 228 bytes. Alcance Quellouno `CU104`: 867 calicatas, 490 ensayos, dos omitidos y 1080 avisos. La verificación final aprobó: 82 hojas, ZIP válido y VBA idéntico al baseline; apertura normal en Microsoft Excel sin reparación, sólo lectura, recálculo completo en 7.14 segundos con macros y eventos deshabilitados, y cierre sin guardar. `BD_PR!A17=CU1041005867` y `A868=CU1041006718` coinciden con `BD_PR_PE`; `TRAMO!A2=CU104`. Esto verifica el archivo real, pero la impresión, las acciones VBA y la aceptación institucional siguen pendientes.

Siguen pendientes: Proctor ABC dentro del maestro; informe individual Excel dedicado para variantes CBR (bloqueo 422 activo); ampliar el selector histórico `Res` de 60 códigos; fotografías remotas en las salidas y prueba de eventos/acciones de macros. Los avisos y los dos omitidos requieren revisión institucional.

### CBR variantes en el maestro: alcance V1 verificado (12/10/2026)

`cbr_variantes.py` integra Anillo, Inalterada y A25 como una hoja independiente por ensayo, basada en el formato original correspondiente. No sustituye el CBR estándar ni mezcla sus valores en `CBR_BD`. Cada clon contiene parámetros, datos crudos, fórmulas vivas y una curva XY propia de doce penetraciones. `_MAPA` registra las rutas del payload y sus celdas efectivas. Las hojas y partes originales (VBA, dibujos, gráficos y medios) permanecen idénticas por hash; no se ejecutaron macros.

- Anillo: calibración lineal certificada en libras; A25: calibración cuadrática certificada en libras, con escala explícita. Ambas convierten a kg con `0.453592` y dividen por el área declarada. La rama histórica A25 modo 2 no se interpreta ni reutiliza: su expresión ambigua no es una calibración válida.
- Inalterada: una muestra, carga directa en kg y condición SATURADO/NO SATURADO. El volumen saturado añade expansión medida a la geometría real; la altura útil ya debe excluir el disco. No se inventan tres probetas ni un resultado al 95/100% para esta modalidad.
- Los tres formatos exigen certificado, área y cargas patrón, geometría y masas reales, cápsulas, expansión y doce cargas. Corrección del origen: desplazamiento manual explícito dentro de la curva, no tangente automática supuesta. Si CBR 0.2 supera 0.1, sólo se adopta con repetición confirmada. La interpolación Anillo/A25 al 95/100% se publica únicamente con tres densidades ordenadas, MDS dentro del intervalo y adopción válida por molde; no extrapola.
- Las cámaras de celdas, capturas y botones/VML históricos no se transplantan al clon: conservaban resultados de ejemplo y producían una apertura incompatible. Los originales siguen preservados. Se crean curvas OOXML reales a partir de los datos propios; las macros específicas de esos botones no se prometen.

Prueba reproducible: `python scripts/xlsm_builder/probar_maestro_variantes_cbr.py --excel`. Aprobó apertura normal sin reparación y con macros deshabilitadas; ocho comparaciones de cargas/densidades con el original, carga directa Inalterada, adopción, y edición de carga negativa, área cero, certificado vacío, expansión invertida y repetición no confirmada. También valida las tres modalidades, rechazo de datos incompletos/booleanos y hashes de las partes originales. Las comprobaciones nativas usan copias temporales y originales sólo lectura, sin guardar cambios en éstos. No reemplaza una revisión institucional de impresión, gráficos completos o acciones VBA. El informe individual dedicado y la integración Proctor ABC en maestro siguen pendientes.

### Capacidad de calicatas y espejos de perfil (12/10/2026)

El recorrido real detectó que el original sólo tenía fórmulas `BD_PR!A2:A16`, aunque el worker aceptaba hasta 1000 calicatas. Se materializan ahora las claves/formatos de todas las filas exportadas, las claves se vinculan al tramo específico y no al selector global `TRAMO!J1`, y `BD_PR_PE`/`TRAMO_PE` reflejan las entradas completas de las hojas MTC. Las fórmulas de inventario `BD_ENS` y los rangos de búsqueda `BD_PR`/`BD_PR_PE` antes fijados a fila 16/18 se amplían al alcance exportado. No se reemplazan profundidades capturadas por fórmulas históricas.

`python scripts/xlsm_builder/probar_maestro_capacidad_calicatas.py --excel` aprobó fixtures de 20 y 867 calicatas en dos tramos: claves, estilos, espejos, búsquedas de F_GR/Registro y hashes originales. Aprobó además apertura normal y recálculo nativo de 867 calicatas, verificando claves, tramos, espejos e inventario hasta fila 868 con macros deshabilitadas. No equivale a impresión/revisión nativa del libro real. La lista histórica del selector `Res` sigue limitada a 60 códigos y lo comunica mediante aviso; no implica pérdida de los datos en las bases, pero continúa siendo una limitación de navegación interactiva pendiente.

### Proctor ABC en maestro, integración sintética limitada (12/10/2026)

`backend/python_worker/proctor_abc_maestro.py` conserva las rutas exactas desde `general_fields` y `tables` tanto anidadas como aplanadas y comprueba la gradación acumulada Nº4/3/8/3/4 (0..100%, decreciente por tamaño, retenido 3/4 estrictamente menor a 30%). Con método especificado A, B, C o Automático guardado, asigna A/B/C conforme a los umbrales del cálculo web vigente y contrasta, cuando exista, el método histórico calculado. No se acepta un resultado almacenado sin gradación ni se supone un método desde una etiqueta antigua.

El maestro exige dimensiones reales y compatibles con el molde nominal, golpes/capa efectivamente declarados, cinco capas, martillo declarado cercano a 10 lb y cuatro probetas con masas y cápsulas coherentes. Si faltan datos o no cumplen esas condiciones, **omite ese ensayo con aviso** y lo cuenta en `tipos_pendientes`. Los ensayos validados producen una hoja independiente `Proctor ABC <id>` con mediciones, gradación, método trazable, volumen calculado mediante geometría real, humedades y densidades vivas, interpolación cúbica de cuatro puntos, máximo interior de dicha curva y gráfico XY propio. El 30% exacto se excluye expresamente hasta interpretación institucional del borde normativo. `_MAPA` consigna cada dato de entrada y la celda de su ficha; el F_PR histórico se conserva sin simular que representa ese método.

**Actualización de fase 1 (12/10/2026):** el maestro se alineó al cálculo provisional de las otras salidas: interpolación cúbica con cuatro probetas, grilla **discreta de 201 nodos** desde mínimo −5% hasta máximo +5% del rango medido y máximo en el primer nodo ganador. Sólo entrega MDS/OCH si éste está estrictamente dentro del intervalo de humedades medidas. El gráfico conserva una muestra visual de 41 nodos sobre el mismo dominio; sus datos no sustituyen los 201 nodos del cálculo. El motor web ahora rechaza menos de cuatro muestras, duplicados, datos físicos inválidos o máximos extrapolados. El constructor fuente del individual se adaptó al mismo contrato y eliminó el respaldo cuadrático; **la plantilla `.xlsm` individual vigente no ha sido sustituida**. No se ha demostrado equivalencia editorial o de macros con `F_PR`, y el método definitivo necesita aprobación del laboratorio.

Prueba reproducible: `python scripts/xlsm_builder/probar_maestro_proctor_abc.py --excel`. Con 20 calicatas sintéticas y cinco ensayos: **cuatro integrados A/B/C/C** (incluido C explícito aunque el automático recomendaría A), uno omitido por frontera 30% con aviso; validación de entradas planas/anidadas, nueve casos inválidos y método histórico discordante. Excel abrió sin reparación con macros/eventos deshabilitados, recalculó las cuatro curvas XY y obtuvo MDS aproximadamente 1.903 g/cm³ y **OCH 10.386%** en los casos creados; se cotejaron los 201 nodos contra una referencia Python independiente. ZIP válido, hashes del VBA, gráficos/dibujos y medios **originales** conservados; ningún ensayo histórico fue alterado. La regresión `python scripts/xlsm_builder/probar_maestro_capacidad_calicatas.py --excel` aprobó 20/867 calicatas en pruebas previas.

El constructor fuente del **informe individual** `scripts/xlsm_builder/construir_proctor.py` elimina el volumen ficticio de 2124 cm³, valida equipo/gradación/masas y aplica cuatro probetas y máximo interior sobre grilla 201 sin respaldo cuadrático. `python -m unittest scripts/xlsm_builder/test_construir_proctor.py -v`, con `PROCTOR_TEST_EXCEL=1`, aprobó **4/4 pruebas** sobre un XLSX temporal **pre-VBA** en Excel COM: métodos A/B/C con MDS **1.90304 g/cm³** y OCH **10.3860%**, además de rechazos por datos incompletos/erróneos. En el mismo fixture, el maestro devolvió MDS aproximadamente **1.90300–1.90302 g/cm³** y OCH **10.386%**; son coincidencias numéricas *técnicas* bajo prueba sintética, no tolerancias aprobadas. **El 13 de octubre se regeneró y publicó la plantilla individual**, con QA independiente, prueba local del worker y hash remoto aprobados según los hitos siguientes. La descarga autenticada de un ensayo real y su aceptación por el laboratorio permanecen pendientes.

### Plantilla Proctor individual regenerada: QA local del 13/10/2026

El artefacto base mide **61 408 bytes** y `backend/templates/informe_proctor.xlsm` regenerado **77 082 bytes**. QA independiente aprobó integridad ZIP, fórmulas y casos de borde; Excel verificó métodos A/B/C con MDS **1.90304 g/cm³** y OCH **10.3860%**. La estructura contiene **cuatro hojas**, `_MAPA` oculta, `fullCalcOnLoad=true`, **un gráfico con tres series** y área de impresión **A1:I83**. El proyecto VBA tiene SHA-256 `fc1b89e491ba49ad14bf461a1e1a4542e193f788db123b5bc6594e7a61911059`.

El flujo local de `excel_reporte.py` aprobó **tres payloads sintéticos A/B/C**, verificando **41 celdas** de geometría, metadatos, retenidos, masas y humedades. Los archivos generados recalcularon MDS **1.90303879 g/cm³** y OCH **10.386%**, con un gráfico, ZIP válido y VBA idéntico; SHA-256 del paquete de la plantilla: `4a9c85be7c85aca671b0616c0f7544e1ba2818e375977511a2bc5831c49826d8`. La revisión independiente del ZIP también aprobó.

Estado: artefacto y worker verificados localmente con muestras sintéticas y nueva plantilla publicada en el hito siguiente. La preservación del VBA no prueba sus eventos. El método conserva carácter provisional hasta la aceptación del laboratorio; fixtures y QA técnica no sustituyen aprobación del procedimiento, impresión ni contraste con ensayos reales.

**Publicación Proctor individual — 13/10/2026:** Fly release **14**, estado **complete**, imagen `01M4TX3TWCP7WDATG9338V88N1`; `/health` respondió **200**. El SHA-256 remoto de `/app/templates/informe_proctor.xlsm` fue `4a9c85be7c85aca671b0616c0f7544e1ba2818e375977511a2bc5831c49826d8`, idéntico al artefacto local aprobado. Esta verificación demuestra publicación y presencia de la plantilla correcta. No se completó una descarga autenticada de un ensayo real desde la UI: la sesión había expirado y la página solicitó iniciar sesión. Los payloads A/B/C del worker local siguen siendo sintéticos; datos reales, impresión, ejecución de macros y aceptación del laboratorio continúan pendientes.

**Bloqueo mínimo corregido (12/10/2026):** Excel COM inicialmente rechazaba el maestro de 1 a 10 calicatas por fórmulas históricas residuales en filas vacías de `BD_PR` y su espejo `BD_PR_PE`. El worker normaliza las fórmulas del bloque histórico y evita claves ficticias en filas sin muestras. `python scripts/xlsm_builder/probar_maestro_minimo.py` aprobó apertura nativa y recálculo con **1 calicata sin ensayos** y con **1, 2, 3, 4, 5, 10, 15 y 20 calicatas** con Proctor ABC, comprobando que no aparecen códigos de muestra en filas vacías. También aprobaron `python scripts/xlsm_builder/probar_maestro_proctor_abc.py --calicatas=5 --excel`, la variante de 20 calicatas con `--excel`, `python scripts/xlsm_builder/probar_maestro_capacidad_calicatas.py --excel` para **20 y 867 calicatas**, y la regresión CBR. Las comprobaciones ZIP y hash confirmaron preservación del VBA original; **no se ejecutaron macros**.

**Publicación backend Fly.io v13 — 2026-10-12:** despliegue informado con **EXIT 0**, release **v13** publicado, `/health` con respuesta **200**, endpoints protegidos sin autenticación con respuesta **401**, e imagen desplegada que incluye el soporte Proctor ABC y excluye `.env`. Es una verificación de publicación y controles técnicos, **no una certificación de equivalencia con el Excel MTC original**.

**Limitaciones vigentes:** en una batería concatenada CBR → ABC → capacidad se observó una vez `lxml.etree.SerialisationError: IO_ENCODER` al serializar un maestro ABC de 20 calicatas; la ejecución aislada posterior aprobó. Este error intermitente no tiene causa raíz demostrada ni debe considerarse descartado. Permanecen pendientes las pruebas con datos reales, la aceptación institucional y de impresión, la ejecución de macros VBA y la paridad numérica/editorial exacta con `F_PR` y el informe Proctor individual. Los fixtures sintéticos y el release v13 no prueban esos criterios.
