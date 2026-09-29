/**
 * storageService.js
 * Driver de almacenamiento de archivos sobre Oracle Cloud Object Storage (API S3-compatible).
 * Reemplaza a Vercel Blob (cuota agotada) y al NAS WebDAV (caído) como almacenamiento de
 * archivos grandes (mallas OBJ, imágenes, KML, Excel).
 *
 * Variables de entorno (configuradas en Fly secrets):
 *   OCI_NAMESPACE, OCI_REGION, OCI_BUCKET, OCI_ACCESS_KEY, OCI_SECRET_KEY
 */
const { S3Client, PutObjectCommand, DeleteObjectCommand, GetObjectCommand, HeadBucketCommand } = require('@aws-sdk/client-s3');
const { getSignedUrl } = require('@aws-sdk/s3-request-presigner');

const OCI_NAMESPACE = process.env.OCI_NAMESPACE || '';
const OCI_REGION = process.env.OCI_REGION || '';
const OCI_BUCKET = process.env.OCI_BUCKET || '';
const OCI_ACCESS_KEY = process.env.OCI_ACCESS_KEY || '';
const OCI_SECRET_KEY = process.env.OCI_SECRET_KEY || '';
const PRESIGN_EXPIRES_SECONDS = parseInt(process.env.OCI_PRESIGN_EXPIRES_SECONDS || '86400', 10); // 24 h

const STORAGE_BASE_URL = OCI_NAMESPACE && OCI_REGION
    ? `https://${OCI_NAMESPACE}.compat.objectstorage.${OCI_REGION}.oraclecloud.com`
    : '';

let s3Client = null;

function isConfigured() {
    return Boolean(STORAGE_BASE_URL && OCI_BUCKET && OCI_ACCESS_KEY && OCI_SECRET_KEY);
}

function getClient() {
    if (!isConfigured()) {
        throw new Error('[Storage] Faltan variables OCI_* (namespace/region/bucket/access/secret).');
    }
    if (!s3Client) {
        s3Client = new S3Client({
            region: OCI_REGION,
            endpoint: STORAGE_BASE_URL,
            // OCI S3-compat funciona de forma confiable con path-style: base/bucket/key
            forcePathStyle: true,
            credentials: {
                accessKeyId: OCI_ACCESS_KEY,
                secretAccessKey: OCI_SECRET_KEY
            }
        });
    }
    return s3Client;
}

function normalizeFolder(folder) {
    return String(folder || '').replace(/\\/g, '/').replace(/^\/+|\/+$/g, '');
}

function publicUrlFor(folder, fileName) {
    return `${STORAGE_BASE_URL}/${OCI_BUCKET}/${normalizeFolder(folder)}/${fileName}`;
}

function extractKeyFromUrl(fileUrl) {
    if (!fileUrl) return null;
    const prefix = `${STORAGE_BASE_URL}/${OCI_BUCKET}/`;
    if (!String(fileUrl).startsWith(prefix)) return null;
    return String(fileUrl).slice(prefix.length);
}

/**
 * Sube un buffer al bucket y devuelve la URL pública del objeto.
 * (El objeto nace privado: la descarga pública se resuelve con URLs firmadas.)
 */
async function uploadFile(fileBuffer, targetFolder, fileName, contentType = 'application/octet-stream') {
    const folder = normalizeFolder(targetFolder);
    const key = `${folder}/${fileName}`;

    await getClient().send(new PutObjectCommand({
        Bucket: OCI_BUCKET,
        Key: key,
        Body: fileBuffer,
        ContentType: contentType
    }));

    console.log(`[Storage] Subido a Oracle: ${OCI_BUCKET}/${key} (${fileBuffer.length} bytes)`);
    return publicUrlFor(folder, fileName);
}

/**
 * Devuelve una URL firmada de DESCARGA si la URL pertenece a este bucket; si no, null.
 * Con URL firmada el navegador puede descargar directo de Oracle sin pasar por el backend.
 */
async function presignDownloadUrl(fileUrl, expiresSeconds = PRESIGN_EXPIRES_SECONDS) {
    const key = extractKeyFromUrl(fileUrl);
    if (!key) return null;
    return getSignedUrl(
        getClient(),
        new GetObjectCommand({ Bucket: OCI_BUCKET, Key: key }),
        { expiresIn: expiresSeconds }
    );
}

/**
 * Elimina un objeto si la URL pertenece a este bucket. Devuelve true si actuó.
 */
async function deleteFile(fileUrl) {
    const key = extractKeyFromUrl(fileUrl);
    if (!key) return false;
    await getClient().send(new DeleteObjectCommand({ Bucket: OCI_BUCKET, Key: key }));
    console.log(`[Storage] Eliminado de Oracle: ${OCI_BUCKET}/${key}`);
    return true;
}

/**
 * Verificación de conectividad (usada en diagnósticos): lanza si el bucket no es accesible.
 */
async function checkBucket() {
    await getClient().send(new HeadBucketCommand({ Bucket: OCI_BUCKET }));
    return { ok: true, bucket: OCI_BUCKET, base: STORAGE_BASE_URL };
}

module.exports = {
    uploadFile,
    presignDownloadUrl,
    deleteFile,
    checkBucket,
    isConfigured,
    STORAGE_BASE_URL,
    OCI_BUCKET
};
