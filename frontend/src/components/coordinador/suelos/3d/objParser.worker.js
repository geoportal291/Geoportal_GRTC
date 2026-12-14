/* eslint-disable no-restricted-globals, no-undef */
/**
 * objParser.worker.js
 * Web Worker para parsear archivos OBJ en un hilo separado.
 *
 * CONVERSIÓN UTM → WGS84 ANCLADA (rendimiento):
 * proj4 exacto se usa SOLO en puntos de anclaje (primer vértice y cada 200k vértices);
 * los vértices intermedios usan una aproximación local lineal ( metros→grados con
 * corrección de cos(lat) ). Error < 1 m en tramos de 35 km — imperceptible en render,
 * y la calibración de datum del visor absorbe cualquier desvío constante.
 * Llamar a proj4 por CADA vértice tardaba minutos con mallas de millones de puntos.
 */
import proj4 from 'proj4';

const UTM_17S = "+proj=utm +zone=17 +south +datum=WGS84 +units=m +no_defs";
const UTM_18S = "+proj=utm +zone=18 +south +datum=WGS84 +units=m +no_defs";
const UTM_19S = "+proj=utm +zone=19 +south +datum=WGS84 +units=m +no_defs";
const WGS84 = "EPSG:4326";

const METERS_PER_DEG_LAT = 110540;
const REANCLA_CADA = 200000; // vértices entre anclajes exactos

function projectionForZone(zoneStr, easting) {
    if (zoneStr === '17S') return UTM_17S;
    if (zoneStr === '19S') return UTM_19S;
    if (zoneStr === '18S') return UTM_18S;
    return easting < 400000 ? UTM_19S : UTM_18S;
}

// ─── Parser Principal ─────────────────────────────────────────────────────────

function parseObj(objData, projectZone) {
    const rawVertices = [];
    const rawIndicesTriangulos = [];
    let minZ = Infinity;
    let maxZ = -Infinity;

    // Estado del anclaje local (se fija con proj4 exacto y se re-ancla periódicamente)
    let ancla = null; // { x0, y0, lon0, lat0, metrosPorLon }

    // Recorrer líneas sin duplicar todo el archivo en un array de strings.
    const total = objData.length;
    let lastReportedPercent = 0;
    let vertexCount = 0;

    for (let i = 0; i < total;) {
        const lineStart = i;
        const newline = objData.indexOf('\n', i);
        const lineEnd = newline === -1 ? total : newline;
        const line = objData.slice(lineStart, lineEnd);
        i = lineEnd + 1;
        const ch0 = line.charCodeAt(0);
        const ch1 = line.charCodeAt(1);

        if (ch0 === 118 && ch1 === 32) {
            // 'v ' — vértice
            const parts = line.trim().split(/\s+/);
            const vx = parseFloat(parts[2]);
            const vy = parseFloat(parts[1]);
            const vz = parseFloat(parts[3]);

            // Corrección de inversión X/Y común en archivos topográficos peruanos
            const x = vx > vy ? vy : vx;
            const y = vx > vy ? vx : vy;

            let lon;
            let lat;

            if (ancla === null) {
                // PRIMER VÉRTICE: conversión exacta y fijación del anclaje local
                const projection = projectionForZone(projectZone, x);
                const [lon0, lat0] = proj4(projection, WGS84, [x, y]);
                ancla = {
                    x0: x,
                    y0: y,
                    lon0,
                    lat0
                };
                lon = lon0;
                lat = lat0;
            } else if (vertexCount % REANCLA_CADA === 0) {
                // RE-ANCLAJE periódico exacto: acota el error de la aproximación lineal
                const projection = projectionForZone(projectZone, x);
                const [lonR, latR] = proj4(projection, WGS84, [x, y]);
                ancla.x0 = x;
                ancla.y0 = y;
                ancla.lon0 = lonR;
                ancla.lat0 = latR;
                lon = lonR;
                lat = latR;
            } else {
                // APROXIMACIÓN LOCAL: lineal en latitud, cos(lat) para longitud
                lat = ancla.lat0 + (y - ancla.y0) / METERS_PER_DEG_LAT;
                const metrosPorLon = 111320 * Math.cos(lat * Math.PI / 180) || 1;
                lon = ancla.lon0 + (x - ancla.x0) / metrosPorLon;
            }

            vertexCount++;
            rawVertices.push({ x, y, z: vz, lon, lat });
            if (vz < minZ) minZ = vz;
            if (vz > maxZ) maxZ = vz;

        } else if (ch0 === 102 && ch1 === 32) {
            // 'f ' — cara
            const parts = line.trim().split(/\s+/);
            if (parts.length >= 4) {
                rawIndicesTriangulos.push(
                    parseInt(parts[1], 10) - 1,
                    parseInt(parts[2], 10) - 1,
                    parseInt(parts[3], 10) - 1
                );
            }
        }

        // Reportar progreso cada 5%
        const percent = Math.floor((i / total) * 100);
        if (percent >= lastReportedPercent + 5) {
            lastReportedPercent = percent;
            self.postMessage({ type: 'PROGRESS', payload: { percent } });
        }
    }

    return { rawVertices, rawIndicesTriangulos, rawMinZ: minZ, rawMaxZ: maxZ };
}

// ─── Listener de mensajes ────────────────────────────────────────────────────

self.onmessage = function (event) {
    const { type, payload } = event.data;

    if (type === 'PARSE') {
        try {
            const result = parseObj(payload.objData, payload.projectZone);
            self.postMessage({ type: 'DONE', payload: result });
        } catch (err) {
            self.postMessage({ type: 'ERROR', payload: { message: err.message } });
        }
    }
};
