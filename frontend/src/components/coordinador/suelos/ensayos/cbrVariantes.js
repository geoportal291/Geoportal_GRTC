export const PENETRACIONES_CBR = [0, 0.635, 1.27, 1.905, 2.54, 3.175, 3.81, 5.08, 6.35, 7.62, 10.16, 12.7];
export const varianteCBR = (data) => String(data?.general_fields?.variante_cbr ?? data?.['general_fields.variante_cbr'] ?? '').trim().toLowerCase();
export const esVarianteCBR = (data) => !['', 'estándar', 'estandar', 'standard'].includes(varianteCBR(data));
export const datoCBR = (data, path) => path.split('.').reduce((obj, key) => obj?.[key], data) ?? data?.[path];
const numero = (value) => value == null || typeof value === 'boolean' || typeof value === 'object' || String(value).trim() === '' ? null : Number.isFinite(Number(value)) ? Number(value) : null;

export function calcularCBRVariante(data) {
  const get = (path) => numero(datoCBR(data, path));
  const general = (key) => get(`general_fields.${key}`);
  const variante = varianteCBR(data);
  if (!['anillo', 'inalterada', 'inalterado', 'a25'].includes(variante)) return { variante, moldes: {}, advertencias: ['Variante histórica no reconocida. Revise el dato antes de calcular; no se tratará como estándar.'] };
  const tipo = datoCBR(data, 'general_fields.calibracion_tipo');
  const area = general('area_piston_cm2');
  const referencia01 = general('carga_patron_01');
  const referencia02 = general('carga_patron_02');
  const escala = general('anillo_escala');
  const a = general('anillo_a'), b = general('anillo_b'), c = general('anillo_c');
  const avisos = [];
  const esperado = variante === 'anillo' ? 'linear_lb' : variante === 'a25' ? 'polynomial_lb' : 'direct_kg';
  if (tipo !== esperado) avisos.push(`La variante ${variante} requiere conversión ${esperado}; revise el procedimiento.`);
  if (!String(datoCBR(data, 'general_fields.certificado_calibracion') || '').trim()) avisos.push('Registre el certificado vigente del equipo de medición de carga.');
  if (!['linear_lb', 'polynomial_lb', 'direct_kg'].includes(tipo)) avisos.push('Seleccione la conversión de lecturas y registre la calibración vigente.');
  if (!(area > 0)) avisos.push('Se requiere el área real del pistón en cm².');
  if (!(referencia01 > 0 && referencia02 > 0)) avisos.push('Se requieren ambas cargas patrón en kgf/cm².');
  if (['linear_lb', 'polynomial_lb'].includes(tipo) && (!String(datoCBR(data, 'general_fields.certificado_calibracion') || '').trim() || !(escala > 0) || b === null || c === null || (tipo === 'polynomial_lb' && a === null))) {
    avisos.push('Calibración incompleta: certificado, escala y coeficientes deben provenir del equipo.');
  }
  const calibracionValida = avisos.length === 0;
  let cargaInvalida = false;
  const esfuerzo = (lectura) => {
    if (!calibracionValida || lectura === null) return null;
    if (lectura < 0) {
      cargaInvalida = true;
      if (!avisos.includes('Hay lecturas de carga negativas; revise la captura.')) avisos.push('Hay lecturas de carga negativas; revise la captura.');
      return null;
    }
    const x = lectura * (tipo === 'direct_kg' ? 1 : escala);
    const carga = tipo === 'direct_kg' ? x : ((tipo === 'polynomial_lb' ? a * x * x : 0) + b * x + c) * 0.453592;
    if (!(carga >= 0 && Number.isFinite(carga))) {
      cargaInvalida = true;
      if (!avisos.includes('La calibración produce cargas negativas o no finitas; revise coeficientes y certificado.')) avisos.push('La calibración produce cargas negativas o no finitas; revise coeficientes y certificado.');
      return null;
    }
    return carga / area;
  };
  const humedad = (m, condicion) => {
    const tara = get(`tables.cbr_variante_moldes.${m}.tara_${condicion}`);
    const humedo = get(`tables.cbr_variante_moldes.${m}.humedo_${condicion}`);
    const seco = get(`tables.cbr_variante_moldes.${m}.seco_${condicion}`);
    return tara !== null && tara >= 0 && humedo !== null && seco !== null && seco > tara && humedo >= seco ? 100 * (humedo - seco) / (seco - tara) : null;
  };
  const moldes = {};
  for (const m of ['m1', ...(variante.startsWith('inalterad') ? [] : ['m2', 'm3'])]) {
    const base = `tables.cbr_variante_moldes.${m}`;
    const diametro = get(`${base}.diametro_cm`), altura = get(`${base}.altura_util_cm`);
    const volumen = diametro > 0 && altura > 0 ? Math.PI * diametro * diametro * altura / 4 : null;
    const inicial = get(`tables.cbr_variante_expansion.h0.${m}_mm`), final = get(`tables.cbr_variante_expansion.h96.${m}_mm`);
    const delta = inicial !== null && final !== null && final >= inicial ? final - inicial : null;
    const volumenDespues = volumen !== null && delta !== null ? volumen + delta / 10 * Math.PI * diametro * diametro / 4 : null;
    const peso = get(`${base}.peso_molde`);
    const condiciones = {};
    for (const condicion of ['antes', 'despues']) {
      const total = get(`${base}.peso_molde_suelo_${condicion}`);
      const w = humedad(m, condicion);
      const volumenCondicion = condicion === 'antes' ? volumen : volumenDespues;
      const densidad = volumenCondicion > 0 && peso !== null && peso >= 0 && total > peso ? (total - peso) / volumenCondicion : null;
      condiciones[condicion] = { humedad: w, densidad_humeda: densidad,
        densidad_seca: densidad !== null && w !== null ? densidad / (1 + w / 100) : null };
    }
    const curva = PENETRACIONES_CBR.map((mm, i) => ({ mm, esfuerzo: esfuerzo(get(`tables.cbr_variante_penetracion.p${i}.${m}_dial`)) }));
    const origen = get(`${base}.correccion_origen_mm`);
    const interpolar = (target) => {
      if (origen === null || origen < 0 || cargaInvalida) return null;
      const objetivo = target + origen;
      for (let i = 0; i < curva.length; i++) {
        if (curva[i].mm === objetivo) return curva[i].esfuerzo;
        if (i > 0 && curva[i - 1].mm < objetivo && objetivo < curva[i].mm && curva[i - 1].esfuerzo !== null && curva[i].esfuerzo !== null) {
          const anterior = curva[i - 1], siguiente = curva[i];
          return anterior.esfuerzo + (siguiente.esfuerzo - anterior.esfuerzo) * (objetivo - anterior.mm) / (siguiente.mm - anterior.mm);
        }
      }
      return null;
    };
    const stress01 = interpolar(2.54), stress02 = interpolar(5.08);
    const cbr01 = stress01 !== null && referencia01 > 0 ? 100 * stress01 / referencia01 : null;
    const cbr02 = stress02 !== null && referencia02 > 0 ? 100 * stress02 / referencia02 : null;
    const requiereRepeticion = cbr01 !== null && cbr02 !== null && cbr02 > cbr01;
    const confirmada = datoCBR(data, `${base}.repeticion_confirmada`) === 'Si';
    const expansion = inicial !== null && final !== null && final >= inicial && altura > 0 ? 100 * (final - inicial) / (altura * 10) : null;
    const mds = general('mds_referencia');
    const condicionMuestra = datoCBR(data, `${base}.condicion`);
    const condicionValida = !variante.startsWith('inalterad') || ['SATURADO', 'NO SATURADO'].includes(condicionMuestra);
    moldes[m] = { volumen, volumen_despues: volumenDespues, ...condiciones, curva, expansion, condicion: condicionMuestra,
      densidad_ensayo: !condicionValida ? null : condiciones[condicionMuestra === 'SATURADO' ? 'despues' : 'antes'].densidad_seca,
      cbr_01: cbr01, cbr_02: cbr02,
      cbr_adoptado: !condicionValida || cbr01 === null || cbr02 === null ? null : requiereRepeticion ? confirmada ? cbr02 : null : cbr01,
      compactacion: !variante.startsWith('inalterad') && mds > 0 && condiciones.antes.densidad_seca !== null ? 100 * condiciones.antes.densidad_seca / mds : null,
      advertencia: !condicionValida ? 'Indique si la muestra inalterada fue ensayada saturada o no saturada.' : requiereRepeticion && !confirmada ? 'CBR 0.2″ supera 0.1″: confirme el resultado en una repetición antes de adoptar.' : origen === null || origen < 0 ? 'Defina una corrección de origen no negativa; use 0 si no corresponde corregir.' : cbr01 === null || cbr02 === null ? 'Lecturas o parámetros insuficientes para obtener ambos CBR; no se extrapola la curva.' : '' };
  }
  return { variante, moldes, advertencias: avisos };
}
