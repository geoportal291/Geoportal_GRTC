import React from 'react';
import { calcularCBRVariante, datoCBR, PENETRACIONES_CBR, varianteCBR } from './cbrVariantes';

const mostrar = (number) => number == null ? 'Sin resultado' : Number(number).toFixed(3);
export default function CBRVariantePanel({ data, onInputChange, soloResultados = false }) {
  const resultado = calcularCBRVariante(data);
  const moldes = Object.keys(resultado.moldes);
  const field = (path, label, options) => <label key={path} className="d-block mb-2">{label}
    {options ? <select className="form-control" name={path} value={datoCBR(data, path) ?? ''} onChange={onInputChange}>
      <option value="">Seleccione</option>{options.map((option) => <option key={option} value={option}>{option}</option>)}
    </select> : <input className="form-control" type={path.endsWith('certificado_calibracion') ? 'text' : 'number'}
      step="any" name={path} value={datoCBR(data, path) ?? ''} onChange={onInputChange} />}
  </label>;
  return <section aria-label="Procedimiento CBR por variante">
    <h3>CBR · {varianteCBR(data)}</h3>
    <p>Datos de esta variante separados del CBR estándar. Calibraciones y dimensiones deben corresponder al equipo y muestra utilizados.</p>
    {soloResultados && <section aria-label="Trazabilidad de calibración CBR">
      <h4>Calibración y parámetros del ensayo</h4>
      <p>Conversión: {datoCBR(data, 'general_fields.calibracion_tipo') || 'Pendiente'} · Certificado: {datoCBR(data, 'general_fields.certificado_calibracion') || 'Pendiente'}.</p>
      <p>Área pistón: {datoCBR(data, 'general_fields.area_piston_cm2') ?? 'Pendiente'} cm² · Patrones: {datoCBR(data, 'general_fields.carga_patron_01') ?? 'Pendiente'} / {datoCBR(data, 'general_fields.carga_patron_02') ?? 'Pendiente'} kgf/cm².</p>
      {datoCBR(data, 'general_fields.calibracion_tipo') !== 'direct_kg' && <p>
        Coeficientes certificados (carga en lbf): a = {datoCBR(data, 'general_fields.anillo_a') ?? 'Pendiente'};
        b = {datoCBR(data, 'general_fields.anillo_b') ?? 'Pendiente'}; c = {datoCBR(data, 'general_fields.anillo_c') ?? 'Pendiente'};
        escala de lectura = {datoCBR(data, 'general_fields.anillo_escala') ?? 'Pendiente'}.
        {datoCBR(data, 'general_fields.calibracion_tipo') === 'linear_lb' ? ' Modo lineal: a no se utiliza.' : ' Modo cuadrático: carga = a·(lectura·escala)² + b·(lectura·escala) + c.'}
      </p>}
      <p>MDS referencia: {datoCBR(data, 'general_fields.mds_referencia') ?? 'Pendiente'} g/cm³ · OCH referencia: {datoCBR(data, 'general_fields.och_referencia') ?? 'Pendiente'}%.</p>
    </section>}
    {!soloResultados && <>
      {field('general_fields.calibracion_tipo', 'Conversión del procedimiento: linear_lb (lineal lbf), polynomial_lb (cuadrática lbf), direct_kg (carga kgf)',
        [resultado.variante === 'anillo' ? 'linear_lb' : resultado.variante === 'a25' ? 'polynomial_lb' : 'direct_kg'])}
      {field('general_fields.certificado_calibracion', 'Certificado vigente de calibración / identificación de equipo')}
      {['area_piston_cm2', 'carga_patron_01', 'carga_patron_02', 'mds_referencia', 'och_referencia'].map((key, i) => field(`general_fields.${key}`,
        ['Área real pistón (cm²)', 'Esfuerzo patrón 0.1″ (kgf/cm²)', 'Esfuerzo patrón 0.2″ (kgf/cm²)', 'MDS de referencia (g/cm³)', 'OCH de referencia (%)'][i]))}
      {datoCBR(data, 'general_fields.calibracion_tipo') !== 'direct_kg' && <>
        <p>Carga calibrada en lbf = a·(lectura·escala)² + b·(lectura·escala) + c. En modo lineal se omite a.</p>
        {['anillo_a', 'anillo_b', 'anillo_c', 'anillo_escala'].map((key, i) => field(`general_fields.${key}`,
          ['Coeficiente a (cuadrático)', 'Coeficiente b (pendiente)', 'Coeficiente c (intercepto; ingrese 0 si corresponde)', 'Escala de la lectura de dial según certificado'][i]))}
      </>}
      {moldes.map((m) => <fieldset key={m} className="card p-3 mb-3">
        <legend>{m.toUpperCase()} · {resultado.variante.startsWith('inalterad') ? 'Muestra inalterada' : 'Molde compactado'}</legend>
        {resultado.variante.startsWith('inalterad') && field(`tables.cbr_variante_moldes.${m}.condicion`, 'Condición de ensayo', ['NO SATURADO', 'SATURADO'])}
        {['diametro_cm', 'altura_util_cm', 'peso_molde', 'peso_molde_suelo_antes', 'peso_molde_suelo_despues'].map((key, i) => field(`tables.cbr_variante_moldes.${m}.${key}`,
          ['Diámetro interior real (cm)', 'Altura útil de suelo, descontando disco (cm)', 'Masa molde/base (g)', 'Masa molde + suelo antes inmersión (g)', 'Masa molde + suelo después inmersión (g)'][i]))}
        {['antes', 'despues'].map((condicion) => <div key={condicion}><h4>Humedad {condicion === 'antes' ? 'antes' : 'después'} de inmersión</h4>
          {['tara', 'humedo', 'seco'].map((key, i) => field(`tables.cbr_variante_moldes.${m}.${key}_${condicion}`, ['Tara (g)', 'Tara + suelo húmedo (g)', 'Tara + suelo seco (g)'][i]))}
        </div>)}
        <h4>Expansión · lecturas reales en mm</h4>
        {['h0', 'h24', 'h48', 'h72', 'h96'].map((key) => field(`tables.cbr_variante_expansion.${key}.${m}_mm`, `${key.slice(1)} horas (mm)`))}
        <h4>Penetración · {datoCBR(data, 'general_fields.calibracion_tipo') === 'direct_kg' ? 'carga kgf' : 'lectura del dial'}</h4>
        {PENETRACIONES_CBR.map((mm, i) => field(`tables.cbr_variante_penetracion.p${i}.${m}_dial`, `${mm} mm`))}
        {field(`tables.cbr_variante_moldes.${m}.correccion_origen_mm`, 'Corrección de origen determinada en la curva (mm); 0 si no aplica')}
        {field(`tables.cbr_variante_moldes.${m}.repeticion_confirmada`, '¿La repetición confirma que CBR 0.2″ supera 0.1″?', ['No', 'Si'])}
      </fieldset>)}
    </>}
    {resultado.advertencias.map((aviso) => <p key={aviso} role="status">{aviso}</p>)}
    {moldes.map((m) => {
      const valores = resultado.moldes[m];
      return <div key={m} className="card p-3 mb-3"><h4>Resultados {m.toUpperCase()}</h4>
        <table className="table"><tbody>
          <tr><th>Volumen útil (cm³)</th><td>{mostrar(valores.volumen)}</td></tr>
          {resultado.variante.startsWith('inalterad') && <>
            <tr><th>Condición ensayada</th><td>{valores.condicion || 'Pendiente'}</td></tr>
            <tr><th>Densidad seca de la condición ensayada (g/cm³)</th><td>{mostrar(valores.densidad_ensayo)}</td></tr>
          </>}
          {['antes', 'despues'].map((condicion) => <React.Fragment key={condicion}>
            <tr><th>Humedad {condicion} (%)</th><td>{mostrar(valores[condicion].humedad)}</td></tr>
            <tr><th>Densidad seca {condicion} (g/cm³)</th><td>{mostrar(valores[condicion].densidad_seca)}</td></tr>
          </React.Fragment>)}
          <tr><th>Expansión a 96 h (%)</th><td>{mostrar(valores.expansion)}</td></tr>
          <tr><th>CBR 0.1″ (%)</th><td>{mostrar(valores.cbr_01)}</td></tr>
          <tr><th>CBR 0.2″ (%)</th><td>{mostrar(valores.cbr_02)}</td></tr>
          <tr><th>CBR adoptado (%)</th><td>{mostrar(valores.cbr_adoptado)}</td></tr>
          <tr><th>Compactación respecto MDS (%)</th><td>{mostrar(valores.compactacion)}</td></tr>
        </tbody></table>
        {valores.advertencia && <p role="status">{valores.advertencia}</p>}
        {valores.curva.filter((punto) => punto.esfuerzo !== null).length > 1 && (() => {
          const puntos = valores.curva.filter((punto) => punto.esfuerzo !== null);
          const maximo = Math.max(1, ...puntos.map((punto) => punto.esfuerzo));
          return <figure><svg viewBox="0 0 520 250" role="img" aria-label={`Curva penetración esfuerzo ${m}`} style={{ width: '100%', maxWidth: 650 }}>
            <path d="M50 10 V210 H510" fill="none" stroke="black" />
            <polyline points={puntos.map((punto) => `${50 + punto.mm / 12.7 * 450},${210 - punto.esfuerzo / maximo * 190}`).join(' ')} fill="none" stroke="#176bad" strokeWidth="2" />
            <text x="190" y="240">Penetración (mm), 0 – 12.7</text>
            <text x="55" y="20">Esfuerzo kgf/cm² (máximo {maximo.toFixed(2)})</text>
          </svg><figcaption>Curva calibrada sin desplazamiento de origen. Corrección declarada: {datoCBR(data, `tables.cbr_variante_moldes.${m}.correccion_origen_mm`) ?? 'pendiente'} mm.</figcaption></figure>;
        })()}
        <table className="table"><thead><tr><th>Penetración (mm)</th><th>Esfuerzo calibrado (kgf/cm²)</th></tr></thead>
          <tbody>{valores.curva.map((punto) => <tr key={punto.mm}><td>{punto.mm}</td><td>{mostrar(punto.esfuerzo)}</td></tr>)}</tbody>
        </table>
      </div>;
    })}
    <p>La corrección de origen es explícita y verificable. No se sustituye por ajustes automáticos de la curva ni extrapolaciones sin datos.</p>
  </section>;
}
