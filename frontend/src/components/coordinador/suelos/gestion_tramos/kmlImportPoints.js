import { fromLatLon } from 'utm';

export function buildKmlImportPoints(geojson, zone = '18L') {
  const zoneNumber = Number(String(zone).match(/\d+/)?.[0]);
  if (![17, 18, 19].includes(zoneNumber)) throw new Error('La zona UTM del tramo debe ser 17, 18 o 19.');
  const points = new Map();
  for (const feature of geojson?.features || []) {
    if (feature.geometry?.type !== 'Point') continue;
    const name = String(feature.properties?.name || '').trim();
    const code = name.replace(/^km\s*/i, '').replace(/\s/g, '').replace(/m$/i, '');
    let meters;
    if (/^\d+\+\d+(\.\d+)?$/.test(code)) { const [km, m] = code.split('+').map(Number); meters = km * 1000 + m; }
    else if (/^\d+(\.\d+)?$/.test(code)) meters = Number(code);
    else continue;
    if (!Number.isFinite(meters) || meters < 0) continue;
    const [lon, lat] = feature.geometry.coordinates || [];
    if (!Number.isFinite(lon) || !Number.isFinite(lat) || lon < -180 || lon > 180 || lat < -80 || lat > 84) continue;
    const utm = fromLatLon(lat, lon, zoneNumber);
    const codigo = `${Math.floor(meters / 1000)}+${String(meters % 1000).padStart(3, '0')}`;
    points.set(codigo, { codigo, nombre: `KML: ${name || codigo}`, coordenada_este: Number(utm.easting.toFixed(6)), coordenada_norte: Number(utm.northing.toFixed(6)), zona_utm: zoneNumber, hemisferio_utm: lat < 0 ? 'S' : 'N' });
  }
  return Array.from(points.values());
}
