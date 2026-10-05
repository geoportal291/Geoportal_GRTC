# Matriz de paridad de Mecánica de Suelos

Actualización: 2026-10-05. Esta matriz separa implementación, prueba y equivalencia literal; una plantilla generada no demuestra ejecución de VBA en Excel.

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
| PR_DE_BD, PR_HU_BD, BD_PR_2, F_PR/Proctor2 | Proctor y método ABC | Plantilla individual existente; método requiere integración de granulometría | Comprobar procedimientos A/B/C y parámetros realmente aplicados |
| CBR_BD, BD_CBR_2, CBR_CO_*_BD, F_CBR/Cbr_FORM/Cbr_A25/Anillo/Inalterado | Penetración, expansión y CBR | Informe básico existente; variantes no equivalen solamente a una etiqueta | Captura, cálculo y reporte particular para cada variante |
| Ge_DB/Pe_DB, GePE_Form/GePU_FORM, EA, Abrasión | GE, equivalente de arena, abrasión | Plantillas existentes | Equivalencia numérica y editorial con referencias |
| Cono arena | Calibración, humedad, densidades y compactación | Plantilla nueva `informe_cono_arena.xlsm`, 18 rutas _MAPA | Aceptación de estilo institucional y ejecución en Excel |
| For. Campo LWD | Parámetros reales del equipo y 5 deflexiones | Plantilla nueva `informe_lwd.xlsm`, 14 rutas _MAPA | Confirmar tensión/equipo por certificado; prueba con mediciones de campo |
| Res / Resumen | Ficha por estrato, calicata completa, fotos | Builder por estrato existente; consolidación en desarrollo | Completar todos los estratos, fotos y correspondencia con ensayos |
| CONTROL_GENERACION, TEXTO, DIBUJAR POLILINEAS, PE_PRINT/PE_PRINT2 | Perfil y exportación DXF | Workers perfil Excel/DXF existentes | Comparar simbología, cotas, escala, zonas y paginación |
| UserForms / botones / impresiones | Captura, revisión y descargas dentro Geoportal | Funciones parcialmente reemplazadas web | Matriz de equivalentes de cada comando VBA y lotes |
| Libro maestro único autónomo | Unir ensayos y perfil conservando cálculo/objetos | Pendiente, no se sustituye por compilación de fichas | Resolver referencias, mapas de datos, colisiones y ambos proyectos VBA |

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

Decisión pendiente del usuario: elegir el libro principal que conservará estructura y navegación (MTC 61 hojas con perfiles añadidos, o P_ESTR 15 hojas con ensayos añadidos). Ninguno de los originales reúne ambos conjuntos. La implementación del maestro integrado debe seguir esa elección, con reparación de defectos activos y validación nativa posterior.

El consolidado por calicata implementado es complementario: resumen vinculado a fichas de cada estrato, inventario de ensayos y fotografías locales en directorio permitido. Las imágenes remotas se muestran como referencias con aviso y enlace; no se descargan sin una política de almacenamiento/hosts definida.

## Orden de cierre

1. Integrar y probar descargas cono/LWD y consolidado por calicata con fotos.
2. Conectar ABC y cerrar variantes CBR con procedimientos validados.
3. Mapear datos reales hacia tablas crudas originales y resolver dependencias activas.
4. Construir un maestro único conservando objetos, fórmulas y VBA conciliado.
5. Validar en Excel: cambios de datos, recálculo, gráficos, macros, impresión y apertura sin reparación.
