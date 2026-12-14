# Análisis y plan del gestor de tramos multidisciplinar

**Fecha:** 13 de octubre de 2026. **Revisión 2:** ajustada al alcance de consulta general, trazados y progresivas independientes solicitado por el usuario. **Estado:** planificación para revisión; sin implementación.

## 1. Conclusión

El gestor será la **cabecera territorial y de consulta del proyecto**: administra la identidad y los trazados del tramo principal y sus subtramos, mantiene la ficha básica actual y permite consultar resúmenes de las ingenierías, diseños, costos y aprobaciones en ventanas emergentes. Los módulos técnicos existentes conservan sus funciones de trabajo.

La primera entrega no requiere un motor nuevo de expediente, tareas, dependencias ni aprobación. Requiere distinguir trazados, referencias del proyecto y registros de cada especialidad; conectar consultas básicas y reutilizar el estilo del dashboard. El mapa inicial muestra los trazados, sin cargar los puntos de suelos ni los de otras disciplinas. Las referencias generales existen como capa opcional independiente.

El gráfico enviado ya existe en `DashPrincipal.jsx`. Se utilizará como referencia visual y organizador de accesos debajo del mapa y del panel. Sus porcentajes, estados y duraciones son constantes: no se reutilizarán como información real ni sus flechas bloquearán operaciones.

## 2. Alcance y límites del análisis

Se revisaron las rutas activas de React, navegación, dashboards, módulos técnicos, servicios y endpoints del backend, además de migraciones y respaldos de esquema disponibles en el repositorio.

Esta es una auditoría del código local. No se consultó la base real, no se comprobó el despliegue de cada módulo ni se midió su funcionamiento con todos los datos de producción. Los respaldos SQL muestran estructuras históricas; habrá que contrastarlas con la base objetivo antes de implementar migraciones.

No se modificó código de la aplicación ni se ejecutaron consultas o migraciones durante esta planificación. Este documento es el entregable de la etapa.

## 3. Qué existe realmente

«Implementado» significa que se encontraron pantallas y conexiones de datos en el código; no significa que toda la disciplina esté terminada o aprobada.

| Área | Situación comprobada | Relación actual con proyecto/tramo | Tratamiento propuesto |
|---|---|---|---|
| Proyectos y asignaciones | Gestión y APIs existentes | Proyecto seleccionado compartido | Base del contexto transversal |
| Gestor de tramos/progresivas | Implementado dentro de suelos | Tramo raíz de `progresivas`, con registros hijos | Extraer su responsabilidad general conservando IDs y compatibilidad |
| Mecánica de suelos | Implementación amplia: calicatas, estratos, ensayos, materiales, reportes, mapas y 3D | Proyecto, tramo y progresiva/registro de campo | Primer conector; conservar cálculos y reportes |
| Canteras y fuentes de agua de suelos | Gestión y relaciones existentes | Proyecto, tramo y progresiva de referencia | Integrar referencias y evitar duplicarlas con inventario |
| Tráfico | Módulo existente con estaciones, aforos, cargas, velocidad, origen/destino y reportes | Principalmente proyecto; segmentos propios | Asociar estaciones y rangos; no equiparar automáticamente segmentos homogéneos con tramos generales |
| Tráfico V2 | APIs y cargas existentes; parte de la vista externa usa datos simulados y caché local | Proyecto y segmentos del módulo | Corregir aislamiento y excluir simulaciones de indicadores reales |
| Inventario vial | Gestión de alcantarillas, badenes, puentes, muros, señales, hitos, zonas críticas, interferencias, estructuras y canteras/fuentes | Proyecto y progresivas textuales; calibraciones propias | Conector por asociaciones explícitas y calibración validada |
| Geología y geotecnia | Capas, muestras, clasificación, fotografías y vistas interna/externa | Principalmente proyecto | Asociar capas/registros a uno o varios tramos sin copiar archivos |
| Subáreas geológicas | Pestañas para geomorfología, geodinámica, estabilidad y geotecnia de obras/canteras | Varias reutilizan un dashboard de capas | Diferenciar gestión de evidencia de un cálculo técnico especializado completo |
| Diseño geométrico | Módulo real con capas, edición, importación y versiones | Proyecto | Vincular versiones y alcance territorial al tramo |
| Georreferenciación | Capacidad transversal en mapas y coordenadas; sin módulo dedicado activo localizado | Repartida entre módulos | Servicio común; expediente propio si el proyecto lo exige |
| Topografía | Acceso de menú pendiente; sin ruta activa dedicada localizada | Sin integración de negocio comprobada | Especialidad pendiente, con entregables propios |
| Hidrología | Acceso pendiente; sin módulo independiente activo localizado | Sin integración comprobada | Desarrollar separadamente; fuentes de agua no equivalen a estudio hidrológico |
| Seguridad vial, estudio básico | Menú pendiente; señales sí existen en inventario | Inventario parcial, no estudio completo | Aprovechar inventario como insumo y definir estudio/entregables |
| Diseño de pavimento | Catálogo «Próximamente» | Sin módulo completo activo localizado | Nuevo módulo; insumos de tráfico y suelos |
| Diseño estructural | Catálogo pendiente | Obras inventariadas existentes | Inventario de puentes/muros no equivale a diseño estructural aprobado |
| Drenaje y obras de arte / hidráulica | Catálogo pendiente | Alcantarillas/badenes inventariados | Separar inventario, estudio y diseño |
| Diseño de seguridad y señalización | Catálogo pendiente | Señales inventariadas | Nuevo proceso de diseño y revisión |
| Mantenimiento y conservación, riesgos/EVAR, derecho de vía | Nodos del gráfico; sin módulos dedicados activos equivalentes localizados | Sin flujo transversal comprobado | Espacios de entregables primero; módulos técnicos posteriores según prioridad |
| Ambiental y arqueología | Representación en gráfico; rutas de especialista comentadas | Sin módulo activo equivalente localizado | Alcance de proyecto y/o tramos; documentos, evaluaciones y autorizaciones |
| Social y afectaciones | Representación en gráfico | Sin módulo activo equivalente localizado | Alcance territorial y documental, sin forzar asociación a una progresiva |
| Metrados, presupuestos y aprobación del expediente | Nodos del gráfico; no motor de negocio localizado | Sin consolidación real comprobada | Nueva etapa de consolidación y aprobación por versión |
| Reportes globales / índice de expediente | Reportes globales con lista vacía; índice contiene datos de demostración | No índice consolidado real | Alimentarlos desde evidencias y entregables reales |
| Tareas y calendario | Tareas persistidas como anuncios; calendario las consume | Sin vínculo técnico uniforme con proyecto/tramo/especialidad | Conservar anuncios y crear vínculos explícitos para actividades técnicas |
| Usuarios, permisos, auditoría | APIs existentes | Roles, permisos y asignación a proyectos | Reutilizar con validación en servidor por alcance y acción |
| Eventos y funciones sociales internas | Funcionalidades independientes del expediente | Contexto de usuarios/eventos | Mantener fuera del cálculo de avance técnico |

## 4. Problemas que deben resolverse antes de consolidar

1. **Identidad de tramo:** el endpoint de tramos devuelve progresivas raíz. También existen segmentos de calibración vial y tramos homogéneos de tráfico. Son conceptos distintos.
2. **Alcance desigual:** algunas fuentes son por proyecto, otras por tramo y otras por punto. Una capa o documento puede abarcar varios tramos.
3. **Progresivas textuales:** «0+100» puede repetirse en varios ejes, ramales y proyectos. No es una clave global ni permite asignación automática segura.
4. **Avance ficticio o incompleto:** el diagrama tiene porcentajes fijos; geología calcula cobertura de pestañas con capas; otros dashboards cuentan registros. Ninguna de esas métricas acredita aprobación técnica del expediente.
5. **Catálogo contradictorio:** diseño geométrico tiene módulo real, pero el catálogo general lo presenta como «Próximamente». Otros enlaces apuntan a rutas no registradas.
6. **Datos simulados:** parte de Tráfico V2 no puede alimentar el avance consolidado como si fueran datos reales. Su caché requiere aislamiento al cambiar de proyecto.
7. **Permisos heterogéneos:** ocultar opciones del menú no autoriza ni protege una API. El agregador debe validar proyecto, especialidad y acción.
8. **Contratos y rutas duplicados:** existen endpoints repetidos en `index.js`; es necesario identificar cuál responde realmente antes de crear conectores.
9. **Operaciones de reemplazo:** algunas actualizaciones/importaciones pueden sustituir datos asociados. Compartir escritura transversal exige revisar sus efectos antes de ampliarlos.
10. **Carga excesiva:** el panel general no debe descargar todos los ensayos, imágenes, archivos ni GeoJSON de cada ingeniería.
11. **Calendario:** el frontend utiliza `fecha_expiracion`, mientras la respuesta de anuncios contiene `fecha_inicio` y `fecha_fin`. Debe corregirse ese contrato antes de usarlo para seguimiento técnico.
12. **Cambios locales pendientes:** las mejoras recientes del gestor, paginación y gestión KML deben verificarse y activarse en el entorno objetivo; no asumir que ya están publicadas ni que su migración fue aplicada.

## 5. Ideas ordenadas y alcance acordado

### 5.1 Función principal

El gestor es la cabecera territorial del proyecto y una pantalla de consulta general. Define qué tramo se está viendo y permite conocer su situación en cada especialidad. La edición de ensayos, aforos, capas, diseños y cálculos continúa en sus módulos actuales.

Se conservan el mapa grande a la izquierda, la ficha básica a la derecha, el primer tramo seleccionado por defecto y el selector de otros tramos. Debajo de ambos se agrega el gráfico de especialidades. Al seleccionar un nodo se abre una ventana amplia de consulta como la que se mejoró para progresivas.

### 5.2 Tres conceptos separados

| Concepto | Para qué sirve | Comportamiento propuesto |
|---|---|---|
| Trazado del tramo principal y subtramos | Define el eje, la geometría y la relación territorial del proyecto | Visible al abrir el gestor, con el seleccionado destacado |
| Progresivas de referencia del proyecto | Sistema común de ubicación sobre cada eje, utilizable por cualquier disciplina | Capa opcional apagada al inicio; independiente de los puntos de suelos |
| Progresivas o registros de una especialidad | Ubican sus investigaciones, mediciones o elementos técnicos | Se consultan al abrir la disciplina y se muestran en el mapa sólo mediante una acción explícita |

Las progresivas de referencia pertenecen al proyecto y a un eje/trazado concreto. Su intervalo se configura según el proyecto; no se fija a 100 ni a 500 metros para todos. Un subtramo puede heredar el kilometraje del eje principal si es una porción del mismo, o tener su propia referencia si es otro eje/ramal. Esa relación debe declararse, sin reiniciar ni recalcular valores históricos automáticamente.

Según el caso descrito por el usuario, suelos utiliza puntos cada 500 m y tráfico puede utilizar puntos cada 100 m. Son ejemplos de configuración de esas especialidades, no reglas universales ni instrucciones para generar o mover registros actuales. Deben admitirse puntos intermedios, intervalos irregulares, estaciones, rangos y especialidades sin progresivas.

La ubicación común se representa por proyecto, tramo/eje y distancia sobre el trazado. El texto «0+100» es una etiqueta, no una identidad única. Un punto técnico no necesita coincidir exactamente con un marcador de referencia: puede situarse entre referencias. Sus coordenadas y kilometraje deben conservarse, y las discrepancias quedar pendientes de revisión.

### 5.3 Relación entre principal y subtramos

Mantener identidad propia, nombre, descripción, geometría, eje de referencia, inicio/fin y vínculo al tramo principal. Primero hay que verificar qué relaciones ya existen en la aplicación y cuáles faltan. No se asumirá que todos los registros hijos de la tabla actual son subtramos: muchos son progresivas de suelos.

Un resumen del principal debe aclarar si incluye subtramos. Un registro compartido por varios tramos se cuenta una sola vez en un total consolidado. Un dato disponible únicamente para el proyecto se muestra con la etiqueta «Alcance: proyecto», sin atribuirlo falsamente al tramo seleccionado.

## 6. Diseño de la pantalla

### Zona superior: mapa y ficha

- Mapa izquierdo: trazados del proyecto, principal y subtramos; destacar el seleccionado y ajustar la vista a su geometría válida. Sin marcadores de especialidades al iniciar.
- Ficha derecha: mantener nombre, descripción, coordenadas, longitud o valor total con su unidad, intervalo si corresponde y estado. Separar «referencias del proyecto» de «registros de suelos» en los conteos; no llamar longitud a un valor cuya semántica no se haya validado.
- Selector de tramos: conservar «Ver los demás tramos» y expresar la relación principal/subtramo.
- Capas opcionales: referencias del proyecto y datos de la especialidad seleccionada, con leyenda y procedencia distintas. Activar una capa no modifica registros.
- Si falta el trazado, mostrarlo como pendiente; no sustituirlo silenciosamente por una línea que una calicatas, estaciones o puntos KML.

### Zona inferior: gráfico de consulta

Gráfico inspirado en el dashboard y en la imagen: columnas de estudios básicos, diseños de ingeniería, costos y aprobación; filas de ingeniería, ambiental/arqueología y social. Mantener conexiones visuales para orientar la lectura, sin imponer dependencias de negocio nuevas.

Cada nodo abre su resumen del tramo seleccionado. Los dos accesos EMS que aparecen en el gráfico pueden representar etapas distintas, pero deben consultar la misma fuente de suelos y explicar la etapa, sin duplicar sus registros. En móvil se presentará una lista agrupada equivalente, con todos los accesos disponibles.

Un módulo sin implementación puede abrir una ventana que explique su situación y la información disponible. No tendrá datos ficticios ni enlaces rotos. Las duraciones y porcentajes de la imagen sólo aparecerán si existe una fuente validada para ese proyecto.

### Ventana emergente por especialidad

Cabecera con proyecto, tramo/subtramo, especialidad y alcance de los datos. Cuerpo con resumen básico, tabla paginada cuando corresponda y documentación o enlaces existentes. Acciones: cerrar, consultar el módulo completo y, si hay geometrías disponibles, «Mostrar en el mapa».

La ventana se monta por encima del navbar y del header. La carga, errores y paginación se muestran dentro de ella. Debe permitir Escape, gestión del foco, scroll interno y consulta de campos completos. Cambiar de tramo descarta las respuestas anteriores y actualiza el contexto; una ventana abierta no debe seguir mostrando datos del tramo previo.

## 7. Información básica a consultar

| Área | Resumen inicial, condicionado a la fuente real | Representación territorial |
|---|---|---|
| Mecánica de suelos | Puntos/calicatas, ubicación, estado, estratos y acceso a ensayos o informes | Puntos propios de suelos; conservar el panel de progresivas existente como consulta de esta especialidad |
| Tráfico | Estaciones, tipos de estudio y resultados resumidos disponibles | Estaciones, segmentos o puntos propios; no generar progresivas cada 100 m si la fuente actual no las contiene |
| Inventario vial | Tipos de elementos, cantidades y ubicación; enlaces al detalle | Elementos y rangos del inventario |
| Geología/geotecnia | Capas, muestras, documentos y clasificación disponible | Capas/puntos, sin forzar una progresiva |
| Diseño geométrico | Capas, trazados o versiones disponibles y datos de identificación | Geometrías del diseño; distinguirlas del trazado base del gestor |
| Otras ingenierías y diseños | Situación del módulo, información o documentos realmente disponibles | Sólo cuando exista información espacial aplicable |
| Costos | Presupuesto, moneda, versión y resumen si existe una fuente válida | No exige puntos ni progresivas |
| Aprobaciones | Estado, documento, fecha y versión aprobada si están registrados | No exige puntos ni progresivas |

Los campos definitivos de cada resumen se validarán contra sus APIs. Cantidad de archivos, registros o capas no equivale a avance técnico ni aprobación. Si no hay fuente de costos/aprobación, mostrar «Sin información registrada»; si la consulta falla, mostrar el error, no cero.

## 8. Integración técnica y protección de lo existente

1. Conservar tablas, IDs, endpoints, importaciones, cálculos y reportes de cada módulo. Crear adaptadores de consulta que reciban proyecto y tramo, y distingan datos específicos del tramo de datos generales del proyecto.
2. Revisar las asociaciones existentes antes de vincular registros por territorio. No usar nombre ni código kilométrico como única clave. No equiparar segmentos homogéneos de tráfico con subtramos del gestor.
3. Separar procedencia y finalidad de los KML/KMZ: un archivo puede contener trazados, referencias o puntos técnicos. La clasificación debe confirmarse por contenido y contexto; no por color o por intervalo. No reclasificar automáticamente los puntos plomos históricos ni retirar datos.
4. La importación y retirada de puntos existente debe respetar su especialidad y lote. Eliminar un lote no debe eliminar el tramo, su trazado, referencias independientes ni registros técnicos ajenos.
5. Preferir primero una separación lógica y de consultas compatible con el modelo actual. Cualquier cambio de esquema se planifica por separado, con respaldo y verificación de asociaciones; no habrá migración masiva como efecto secundario del rediseño.
6. El dashboard carga únicamente ficha, trazados y catálogo. Los resúmenes se consultan al abrir cada ventana; geometrías técnicas, fotografías y documentos se cargan bajo demanda. Mantener paginación, cancelación y caché acotada por proyecto/tramo/especialidad.
7. Validar en servidor los permisos y la asignación al proyecto. Reutilizar los permisos actuales para consultar y abrir módulos; no introducir acciones nuevas de aprobación en esta entrega.

Quedan fuera de la primera mejora: motor de dependencias, cronograma técnico, desarrollo de todas las disciplinas pendientes, modificación de fórmulas, generación automática de puntos, aprobación de expedientes y consolidación nueva de presupuestos. Podrán planificarse después, por separado.

## 9. Plan de implementación, sujeto a revisión

| Etapa | Trabajo | Resultado verificable |
|---|---|---|
| 0. Validar el modelo territorial | Identificar trazados reales, principal/subtramos, calibraciones, referencias y puntos técnicos; contrastar esquema objetivo e importaciones históricas | Inventario de fuentes y asociaciones; ambigüedades visibles, sin modificar datos |
| 1. Ajustar el mapa y el contexto | Mapa inicial sólo con trazados; mantener selección/ficha y distinguir principal/subtramos; referencias como capa opcional | Al abrir no se cargan ni aparecen puntos de suelos o tráfico; seleccionar un tramo actualiza ficha y trazado |
| 2. Añadir el gráfico y las ventanas | Reutilizar estilo del dashboard, nodos por grupos y modal común con estados de carga y accesibilidad | Cada nodo abre una consulta con el contexto correcto; funciona sobre navbar/header y en pantallas pequeñas |
| 3. Conectar las disciplinas existentes | Suelos primero, después inventario, tráfico, geología/geotecnia y geométrico; resúmenes de consulta y acceso a módulos | Datos reales, origen y alcance claros; cálculos/reportes existentes sin cambios |
| 4. Separar las capas y referencias | Consultas por finalidad, controles de visibilidad y asociaciones revisadas; completar referencias del proyecto sólo mediante una operación definida | Puntos por especialidad independientes; capas opcionales sin mezcla ni generación automática |
| 5. Completar catálogo y validar | Representar disciplinas pendientes, costos y aprobaciones según información disponible; pruebas de permisos/rendimiento y piloto | Todos los nodos tienen una respuesta honesta; sin datos simulados y sin regresiones |

La etapa 0 determina si el trazado ya existe como una geometría independiente y si las referencias están registradas de forma adecuada. Si faltan, su alta/importación tendrá un alcance explícito antes de modificar esquema o registros. El gestor podrá indicar esa ausencia mientras tanto.

Piloto recomendado: un proyecto con tramo principal y un subtramo, referencias generales y datos de suelos. Verificar después tráfico con su propia distribución de puntos y una especialidad sin progresivas. Activar gradualmente una vez validado el piloto.

## 10. Criterios de aceptación y decisiones propuestas

- Apertura inicial: sólo trazados; capas de referencias y puntos técnicos apagadas.
- Principal/subtramo: identificación y kilometraje inequívocos; un hijo de suelos no se convierte automáticamente en subtramo.
- Suelos y tráfico: puntos y conteos separados aunque compartan coordenadas o etiquetas.
- Especialidad sin progresivas: ventana útil sin exigir puntos.
- Referencias: utilizables por todas las disciplinas, con eje y unidades definidos; no obligan a que cada registro coincida con un marcador.
- Consulta por tramo: no mezclar proyectos; datos de alcance general etiquetados; totales sin duplicados.
- Modal: visible por encima de navbar/header, carga interna, tabla paginada y respuestas antiguas descartadas.
- Rendimiento: abrir el gestor no descarga los datos completos de todas las especialidades.
- Importaciones: preservar lotes y procedencia; ninguna eliminación o reclasificación de datos históricos durante la integración.
- Regresión: ensayos, informes, importaciones, mapas y 3D de los módulos actuales siguen funcionando.

**Base de la propuesta:** conservar el dashboard actual, añadir el gráfico debajo y ventanas de información básica. Separar referencias generales de registros técnicos y dejar el trazado como vista inicial.

**Detalles para validar antes de implementar:** intervalo de las referencias del proyecto; si cada subtramo hereda el kilometraje principal o tiene eje propio; campos disponibles de cada resumen y qué datos existentes pueden asociarse inequívocamente a cada tramo. Los intervalos de 500 m y 100 m no se impondrán retroactivamente.

## 11. Evidencia principal del repositorio

Referencias verificadas al preparar este documento; las líneas pueden cambiar con futuras ediciones.

- Rutas activas y rutas comentadas: [App.js](<C:/Users/User/Resilio Sync/geoportal/frontend/src/App.js:164>).
- Gráfico ilustrativo, porcentajes y procedimientos: [DashPrincipal.jsx](<C:/Users/User/Resilio Sync/geoportal/frontend/src/components/coordinador/DashPrincipal.jsx:581>).
- Catálogo de diseños con etiquetas pendientes: [DisenosIngenieria.jsx](<C:/Users/User/Resilio Sync/geoportal/frontend/src/components/coordinador/ingeneria/DisenosIngenieria.jsx:5>).
- Estado de proyecto compartido: [AuthContext.js](<C:/Users/User/Resilio Sync/geoportal/frontend/src/data/contexts/AuthContext.js:22>).
- Identidad actual de tramos: [backend/index.js](<C:/Users/User/Resilio Sync/geoportal/backend/index.js:3651>) y [progresivasService.js](<C:/Users/User/Resilio Sync/geoportal/backend/services/progresivasService.js:1360>).
- Capas y versiones geométricas por proyecto: [backend/index.js](<C:/Users/User/Resilio Sync/geoportal/backend/index.js:7027>).
- Capas geológicas por proyecto: [backend/index.js](<C:/Users/User/Resilio Sync/geoportal/backend/index.js:7368>).
- Elementos de tráfico: [backend/index.js](<C:/Users/User/Resilio Sync/geoportal/backend/index.js:5492>).
- Datos simulados en consulta de tráfico: [TraficoV2External.jsx](<C:/Users/User/Resilio Sync/geoportal/frontend/src/components/coordinador/ingeneria/trafico_v2/TraficoV2External.jsx:376>).
- Reportes globales pendientes: [Reportes.jsx](<C:/Users/User/Resilio Sync/geoportal/frontend/src/components/coordinador/reportes/Reportes.jsx:5>).
- Expediente con datos de demostración: [IndiceExpedienteSPP.jsx](<C:/Users/User/Resilio Sync/geoportal/frontend/src/components/coordinador/ingeneria/IndiceExpedienteSPP.jsx:5>).
- Contrato del calendario: [calendar.jsx](<C:/Users/User/Resilio Sync/geoportal/frontend/src/components/coordinador/calendario/calendar.jsx:25>).

**Resultado de esta etapa:** análisis y planificación listos para revisión. La implementación multidisciplinar todavía no se ha iniciado.
