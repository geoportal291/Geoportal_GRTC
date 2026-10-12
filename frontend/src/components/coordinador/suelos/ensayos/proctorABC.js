// MTC E 115, Manual de Ensayo de Materiales 2016, apartados 2.2 y 2.3.
// Los parámetros describen el procedimiento; no sustituyen la calibración del molde.
export function evaluarProctorABC(n4Input, tresOctavosInput, tresCuartosInput, especificado) {
  const porcentaje = (value) => {
    if (value === null || value === undefined || String(value).trim() === '') return null;
    const number = Number(value);
    return Number.isFinite(number) && number >= 0 && number <= 100 ? number : null;
  };
  const [n4, tresOctavos, tresCuartos] = [n4Input, tresOctavosInput, tresCuartosInput].map(porcentaje);
  const invalid = (advertencia) => ({ metodo: '', capas: '', golpes: '', diametro_mm: '', tamiz_mm: '', advertencia });
  if ([n4, tresOctavos, tresCuartos].some((value) => value === null)) return invalid('Se requieren retenidos válidos en Nº 4, 3/8″ y 3/4″.');
  if (tresCuartos > tresOctavos || tresOctavos > n4) return invalid('Los retenidos acumulados no son coherentes con el orden de los tamices.');
  if (tresCuartos > 30) return invalid('Fuera del alcance de MTC E 115: retenido en 3/4″ superior al 30%.');
  // 2.2 permite hasta 30%, pero 2.3.3.5 describe C con menos de 30%; exigir revisión del borde.
  if (tresCuartos === 30) return invalid('Retenido 3/4″ igual a 30%: revisar la especificación antes de asignar el método.');
  // El valor predeterminado de la UI no demuestra qué procedimiento fue
  // seleccionado/guardado. Sin selección explícita, no asignar método.
  if (especificado === null || especificado === undefined || String(especificado).trim() === '') {
    return invalid('Falta método especificado o selección explícita de Automático.');
  }
  const elegido = String(especificado).trim().toUpperCase();
  const automatico = ['AUTOMATICO', 'AUTOMÁTICO'].includes(elegido);
  if (!automatico && !['A', 'B', 'C'].includes(elegido)) return invalid('Método especificado no reconocido; conserve y revise el dato original.');
  const recomendado = n4 <= 20 ? 'A' : tresOctavos <= 20 ? 'B' : 'C';
  const metodo = automatico ? recomendado : elegido;
  if ((metodo === 'A' && n4 > 20) || (metodo === 'B' && tresOctavos > 20)) return invalid('El método especificado no cumple la gradación requerida por MTC E 115.');
  return { metodo, capas: 5, golpes: metodo === 'C' ? 56 : 25,
    diametro_mm: metodo === 'C' ? 152.4 : 101.6,
    tamiz_mm: metodo === 'A' ? 4.75 : metodo === 'B' ? 9.5 : 19,
    advertencia: automatico ? 'Método recomendado por gradación; prevalece la especificación del material.' : 'Método especificado compatible con la gradación.' };
}

export const parametroProctorABC = (n4, tresOctavos, tresCuartos, especificado, key) =>
  evaluarProctorABC(n4, tresOctavos, tresCuartos, especificado)[key] ?? '';
