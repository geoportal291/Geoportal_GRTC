# Respaldo durable y aplicación de configuraciones 054/055

Preparado y ejecutado el 12 de octubre de 2026. El orquestador confirmó aproximadamente a las 09:27 que ambas migraciones terminaron `verified=true` e idempotencia comprobada en la máquina `83d196ef714de8`. Sólo actualizaron configuración de tipos; no recalcularon ni modificaron ensayos históricos. Los pasos siguientes documentan el procedimiento utilizado; no deben repetirse por cada máquina.

Seleccionar una máquina del backend `geoportal-backend-octubre-0b2x` y mantener su ID en todos los pasos. No ejecutar una migración en cada máquina: ambas usan la misma base de datos. No imprimir ni extraer `DATABASE_URL`; el proceso Node utiliza el entorno existente del servidor.

1. Crear los directorios remotos `/db/migrations` y `/tmp/grtc-config-backups`, con acceso restringido al respaldo. Subir el helper actual a `/app/scripts/aplicar_proctor_054.js` y las dos migraciones originales a `/db/migrations/`, usando `fly sftp put LOCAL REMOTO -a geoportal-backend-octubre-0b2x --machine ID`. Esas rutas resuelven la estructura Docker del helper; no requiere desplegar una imagen sólo para migrar.
2. Crear el directorio local `C:/Users/PC/Desktop/proyecto/aa/geoportal/.private-backups`, excluido de Git y ajeno a directorios públicos. Mantenerlo con permisos de usuario restringidos.
3. Para 054, ejecutar mediante `fly ssh console -a geoportal-backend-octubre-0b2x --machine ID -C "node /app/scripts/aplicar_proctor_054.js --migration 054 --backup-only --backup-dir /tmp/grtc-config-backups"`. Devuelve JSON con ruta y `config_sha256`; sólo bloquea, lee y respalda la configuración, sin UPDATE.
4. Descargar la ruta exacta devuelta con `fly sftp get REMOTO LOCAL -a geoportal-backend-octubre-0b2x --machine ID`. Verificar localmente que SHA-256 de `JSON.stringify(backup.rows)` coincide con `config_sha256`. Comprobar también el hash de la migración contra el archivo original local. Conservar ese archivo local antes de cualquier aplicación.
5. Ejecutar `fly ssh console -a geoportal-backend-octubre-0b2x --machine ID -C "node /app/scripts/aplicar_proctor_054.js --migration 054 --apply --backup-dir /tmp/grtc-config-backups --expected-backup-hash HASH_VERIFICADO"`. Si la configuración cambió desde el respaldo descargado, el helper revierte antes de modificar. Después del UPDATE valida configuración e idempotencia y confirma; conserva un segundo respaldo remoto.
6. Repetir los pasos 3–5 con `--migration 055`, descargando y verificando su propio respaldo antes de aplicar. Requiere que ya exista exactamente un selector `variante_cbr`; de lo contrario revierte sin UPDATE.

El respaldo local es el recuperable durable: el directorio temporal remoto puede desaparecer al reemplazar la máquina. Ante cualquier fallo detener la secuencia; no modificar manualmente los ensayos para compensarlo. Confirmar después las configuraciones y el funcionamiento del frontend compatible. Las pruebas locales del helper son siete y no requieren base de datos.

Respaldos durables confirmados en `.private-backups`, con permisos owner-only, fuera de Git y con hashes de configuración y migración verificados antes de aplicar:

- `tipo_ensayo_proctor_054_1791815187714_b191c3bd.json`
- `tipo_ensayo_cbr_055_1791815194270_676e9b39.json`

Backend publicado: revisión `59ac47c`, imagen `01M4R86DDQWF64VK80EBF5NNXT`. Frontend compatible publicado: revisión `0109871`, imagen `01M4R7TY7NPCCBV28RHH57QY98`. Esta ejecución no implica recálculo retroactivo ni aceptación final de reportes/maestro.

La descarga real final del tramo Quellouno `CU104` terminó a las 09:32 America/Lima: `C:/Users/PC/Downloads/Maestro_MTC_Proyecto_24_Tramo_5676 (1).xlsm`, 4 388 228 bytes, 867 calicatas y 490 ensayos. Dos omitidos y 1080 avisos requieren revisión. La verificación final aprobó ZIP válido, 82 hojas, VBA idéntico al baseline y apertura normal sin reparación en Excel, sólo lectura, recálculo completo en 7.14 segundos y cierre sin guardar; macros y eventos permanecieron deshabilitados. Las claves `BD_PR!A17=CU1041005867`, `A868=CU1041006718` y sus espejos coinciden, y `TRAMO!A2=CU104`. Siguen pendientes Proctor ABC maestro, informe individual CBR de variantes, selector `Res` de 60 códigos, fotografías remotas y aceptación de impresión/eventos de macros.
