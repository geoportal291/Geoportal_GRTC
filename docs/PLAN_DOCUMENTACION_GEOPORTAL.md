# Plan para documentar el Geoportal GRTC

## Propósito

Organizar la documentación técnica y del proyecto de innovación alrededor de lo que existe, lo que está parcialmente implementado y lo que todavía debe comprobarse. Este archivo funciona como índice de trabajo y matriz de evidencias; no sustituye la memoria o informe institucional final.

## Criterio para redactar

Cada afirmación debe tener un estado y una fuente:

- **Verificado en código:** existe evidencia en el repositorio; describe la implementación, no necesariamente su disponibilidad en producción.
- **Documentado, por validar:** aparece en documentos del proyecto, pero falta contrastarlo con la configuración o el servicio activo.
- **Dato del equipo:** requiere confirmación de quienes desarrollaron o usan el sistema.
- **Pendiente:** no completar hasta obtener evidencia.

No presentar el Geoportal como producto terminado. Describir por módulo su estado real: implementado, parcial, prototipo, en pruebas o planificado. Las estimaciones económicas deben rotularse como proyecciones y llevar fecha, supuestos y fuente.

## Índice sugerido para el documento principal

1. **Resumen del proyecto** — problema, usuarios, objetivo, alcance y estado actual.
2. **Contexto y proceso actual (AS-IS)** — cómo se recopilan, consultan, validan y reportan hoy los datos; actores, herramientas, tiempos y problemas observados.
3. **Propuesta y proceso esperado (TO-BE)** — flujo con Geoportal y cambios que efectivamente aporta cada módulo.
4. **Requisitos y alcance** — funciones incluidas, perfiles, restricciones, exclusiones y funcionalidades en desarrollo.
5. **Metodología y evolución** — etapas que realmente siguió el equipo, entregables, ciclos de prueba y mejoras con fechas respaldadas.
6. **Arquitectura del sistema** — frontend, API backend, base de datos, worker Python, almacenamiento, mapas y despliegue; incluir diagrama de contexto y flujo.
7. **Diseño de datos** — modelo entidad-relación, diccionario de tablas/campos, relaciones, catálogos y reglas de integridad.
8. **Componente geoespacial** — coordenadas y SRID confirmados, conversiones, fuentes cartográficas, capas, validación geométrica e índices espaciales existentes.
9. **Implementación por módulos** — proyectos y tramos, progresivas, calicatas y estratos, ensayos, geología, tráfico, inventario vial, diseños, 3D, reportes, calendario y administración. En cada uno: propósito, flujo, datos, estado, evidencia visual y limitaciones.
10. **Seguridad y operación** — autenticación, autorización, manejo de archivos, respaldo, monitoreo y configuración, documentando controles implementados sin revelar secretos.
11. **Pruebas y resultados** — casos, ambiente, muestra, procedimiento, resultados y limitaciones; incluir comparación AS-IS/TO-BE solo con mediciones reales.
12. **Proyección económica** — costos estimados con periodo, moneda, escenario, supuestos y conceptos aún por determinar.
13. **Conclusiones y trabajo futuro** — resultados demostrados, límites actuales y próximos pasos.

### Anexos recomendados

- A. Diccionario de datos completo.
- B. Catálogo de endpoints de la API.
- C. Diagramas de arquitectura, despliegue y flujos.
- D. Capturas de pantalla numeradas del Geoportal.
- E. Casos de prueba y resultados de medición.
- F. Proyección de costos y supuestos.
- G. Evidencias de versiones o entregas, si Git y su historial están disponibles.

## Inventario inicial de información y evidencias

| Tema | Lo que podemos afirmar ahora | Evidencia o fuente | Falta para cerrar |
|---|---|---|---|
| Frontend | La aplicación usa React; hay módulos geográficos con Leaflet, Cesium y motores alternativos Mapbox/MapLibre. | `frontend/package.json`; `frontend/src/components/coordinador/suelos/3d/core/MapEngineFactory.js` | Asociar cada tecnología a los módulos activos y confirmar qué motor queda habilitado en producción. |
| Backend | Hay una API Node.js/Express y servicios agrupados en `backend/services/`. | `backend/index.js`; `backend/services/` | Catálogo de rutas reales por módulo, métodos, autenticación, entradas y salidas. |
| Persistencia | El backend crea una conexión PostgreSQL con `pg`. Un documento de arquitectura menciona PostGIS. | `backend/conexion.js`; `docs/architecture/GEOPORTAL_SYSTEM.md` | Confirmar PostGIS y extensiones en la base activa; documentar tablas, tipos, relaciones e índices reales. |
| Procesamiento Python | FastAPI incluye rutas para OCR/imagen, shapefile, LandXML, IFC y clasificación NLP de suelos. | `backend/python_worker/main.py`; `backend/python_worker/router_3d.py`; `backend/python_worker/router_nlp.py` | Precisar qué rutas se usan en los módulos desplegados, límites de archivos y estado operativo. |
| Cartografía | El código referencia OpenStreetMap, OpenTopoMap, Esri, Overpass, MapTiler, Cesium Ion y MapLibre; algunas alternativas dependen de configuración. | Vistas de `frontend/src/components/coordinador/`; motor `CesiumEngine.js` | Matriz módulo → proveedor → propósito → condición/fallback; confirmar atribuciones y disponibilidad de producción. |
| Almacenamiento | Hay implementaciones para Oracle Object Storage compatible con S3, Vercel Blob y NAS/WebDAV; distintos servicios llaman a distintos drivers. | `backend/services/storageService.js`; `blobStorageService.js`; `nasStorageService.js` | Identificar proveedor efectivo por tipo de archivo/módulo, migraciones de archivos y política de respaldo. |
| Correo | Nodemailer está configurado para enviar correo de verificación mediante Gmail. | `backend/services/emailService.js` | Confirmar si está habilitado en producción y describir el flujo de verificación. |
| Despliegue | Los archivos `fly.toml` describen aplicaciones frontend y backend en Fly.io, región `gru`. | `frontend/fly.toml`; `backend/fly.toml` | Verificar configuración activa. El fallback del frontend y el nombre de app backend declarado no coinciden; confirmar la URL efectiva sin copiar variables secretas. |
| Costos | El equipo propone tratarlos como proyecciones mientras se estabiliza la infraestructura. | Texto de trabajo compartido por el usuario | Tarifas/consumo observados, moneda, periodo, escenarios y fecha de estimación. |
| AS-IS / TO-BE | Hay un ejemplo de flujo propuesto para consulta de calicatas, estratigrafía, ensayos, 3D y reportes. | Texto de trabajo compartido por el usuario | Validar el proceso previo con personal/empresa y respaldarlo con observación, entrevista o registros. |
| Desarrollo y versiones | La documentación propone describir las etapas reales y revisar Git si está disponible. | Texto de trabajo compartido por el usuario | Confirmar uso de Git/GitHub y extraer hitos/fechas desde evidencia, sin inventar cronología. |
| Medición | Se menciona que existen ocho casos cronometrados. | Texto de trabajo compartido por el usuario | Recopilar valores, unidad, tarea, condiciones, participantes y método de cálculo para comparar productividad. |

## Fichas de documentación por módulo

Usar esta plantilla para cada módulo, evitando describir archivo por archivo:

1. **Nombre y propósito**
2. **Usuario o rol que lo utiliza**
3. **Problema o tarea que atiende**
4. **Flujo de uso** (entrada → validación → procesamiento → resultado)
5. **Datos que consulta o modifica** (tablas/campos por confirmar con el diccionario)
6. **Endpoints implicados** (método/ruta y contrato, después de inventariarlos)
7. **Integraciones externas** (proveedor y finalidad, sin credenciales)
8. **Estado real** (implementado, parcial, prototipo, pruebas o planificado)
9. **Evidencia** (captura, prueba, salida o referencia de código)
10. **Limitaciones y pendientes**

## Pendientes de información del equipo

Estas respuestas evitan documentar como hechos las suposiciones del borrador:

1. **Base de datos:** ¿la instancia activa tiene PostGIS instalado y las tablas espaciales usan geometría/geografía? ¿Qué SRID se guarda realmente?
2. **Control de versiones:** ¿el equipo usa Git o GitHub? Si sí, ¿qué hitos se pueden asociar a entregas reales?
3. **Proceso AS-IS:** ¿cómo gestionaba la empresa las calicatas y los ensayos antes del Geoportal? Describir herramientas y pasos reales.
4. **Ocho mediciones:** compartir datos originales y explicar qué tarea mide cada caso.
5. **Estado funcional:** confirmar qué módulos se usan en producción, cuáles están en pruebas y cuáles son prototipos.
6. **Costos:** indicar si se desea usar consumos facturados, cotizaciones o escenarios; agregar periodo y moneda.

## Orden de trabajo recomendado

1. Confirmar datos del equipo que no se deducen del repositorio.
2. Levantar el esquema de datos real y generar el diccionario, revisando el significado funcional con el equipo.
3. Inventariar endpoints desde las rutas registradas en backend y vincularlos con los módulos.
4. Completar diagramas de arquitectura y despliegue; resolver la discrepancia de URL/configuración.
5. Documentar fichas de módulo y estados reales.
6. Incorporar metodología, AS-IS/TO-BE y resultados medidos con evidencia.
7. Preparar proyección económica y anexos.
8. Revisar consistencia: cada afirmación verificable debe apuntar a una fuente o evidencia.

## Fuentes del repositorio consultadas

- `docs/architecture/GEOPORTAL_SYSTEM.md`
- `frontend/package.json` y `backend/package.json`
- `frontend/src/api/config.js` y `frontend/src/api/axios.js`
- `backend/conexion.js` y `backend/index.js`
- `backend/python_worker/main.py`, `router_3d.py` y `router_nlp.py`
- `backend/services/storageService.js`, `blobStorageService.js`, `nasStorageService.js` y `emailService.js`
- `frontend/src/components/coordinador/suelos/3d/core/engines/CesiumEngine.js`
- `frontend/src/components/coordinador/suelos/3d/core/MapEngineFactory.js`
- `frontend/fly.toml` y `backend/fly.toml`

