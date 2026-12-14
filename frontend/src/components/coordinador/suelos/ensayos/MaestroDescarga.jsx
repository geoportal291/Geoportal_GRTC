import React, { useEffect, useRef, useState } from 'react';
import axios from 'axios';
import { useAuth } from '../../../../data/contexts/AuthContext';

export default function MaestroDescarga({ tramoId }) {
  const { API_URL, selectedProjectId, getAuthHeaders } = useAuth();
  const [busy, setBusy] = useState(false);
  const [archivo, setArchivo] = useState(null);
  const [error, setError] = useState('');
  const requestRef = useRef(null);
  useEffect(() => {
    setArchivo(null); setError(''); setBusy(false);
    return () => requestRef.current?.abort();
  }, [selectedProjectId, tramoId]);

  const generar = async () => {
    const controller = new AbortController();
    requestRef.current = controller;
    setBusy(true); setArchivo(null); setError('');
    try {
      const response = await axios.get(`${API_URL}/api/proyectos/${selectedProjectId}/entregable-suelos/maestro-excel`, {
        params: tramoId ? { tramoId } : {}, headers: getAuthHeaders(), responseType: 'blob', signal: controller.signal,
      });
      if (controller.signal.aborted) return;
      const encoded = response.headers['x-maestro-resumen'];
      if (!encoded) throw new Error('No se recibió el resumen del maestro. No se descargará sin comprobar su alcance.');
      const bytes = Uint8Array.from(atob(encoded), (character) => character.charCodeAt(0));
      const resumen = JSON.parse(new TextDecoder().decode(bytes));
      const disposition = response.headers['content-disposition'] || '';
      const utf8 = /filename\*=UTF-8''([^;]+)/i.exec(disposition);
      const simple = /filename="?([^";]+)"?/i.exec(disposition);
      setArchivo({ blob: response.data, resumen, nombre: utf8 ? decodeURIComponent(utf8[1]) : simple?.[1] || 'Maestro_MTC.xlsm' });
    } catch (err) {
      if (controller.signal.aborted) return;
      let message = err.message || 'No se pudo generar el maestro.';
      if (err.response?.data instanceof Blob) {
        try { message = JSON.parse(await err.response.data.text()).error || message; } catch (_) { /* mantener mensaje */ }
      }
      setError(message);
    } finally { if (requestRef.current === controller) setBusy(false); }
  };
  const descargar = () => {
    const url = URL.createObjectURL(archivo.blob);
    const link = document.createElement('a'); link.href = url; link.download = archivo.nombre;
    document.body.appendChild(link); link.click(); link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    setArchivo(null);
  };
  return <section aria-label="Entregables Excel maestro" className="card p-3 my-2">
    <h3>Entregables · Excel maestro MTC</h3>
    <p>{tramoId ? 'Tramo seleccionado' : 'Proyecto completo'}: libro con ensayos, resumen y perfiles. Revisa el alcance y los avisos antes de descargar.</p>
    <button type="button" className="btn btn-success" onClick={generar} disabled={busy || !selectedProjectId}>
      {busy ? 'Generando maestro…' : 'Preparar Excel maestro'}
    </button>
    {!selectedProjectId && <p>Selecciona un proyecto para generar el maestro.</p>}
    {error && <p role="alert">{error}</p>}
    {archivo && <div role="status" className="mt-2">
      <p>Incluidos: {archivo.resumen.calicatas ?? 0} calicatas y {archivo.resumen.ensayos ?? 0} ensayos.</p>
      {archivo.resumen.integrados != null && <p>Ensayos integrados en el maestro: {archivo.resumen.integrados}.</p>}
      {archivo.resumen.omitidos != null && <p>Registros omitidos: {archivo.resumen.omitidos}.</p>}
      {archivo.resumen.tipos_pendientes?.length > 0 && <p>Tipos pendientes: {archivo.resumen.tipos_pendientes.join(', ')}.</p>}
      {(archivo.resumen.omitidos > 0 || archivo.resumen.tipos_pendientes?.length > 0) &&
        <p>Hay ensayos omitidos o tipos pendientes de integrar. Revisa los avisos antes de usar el maestro como entregable.</p>}
      {archivo.resumen.total_avisos > 0 && <>
        <p>El archivo tiene {archivo.resumen.total_avisos} avisos. Revisa los datos faltantes y las observaciones detalladas.</p>
        <ul>{archivo.resumen.avisos.map((aviso, index) => <li key={index}>{aviso}</li>)}</ul>
        {archivo.resumen.total_avisos > archivo.resumen.avisos.length && <p>Los avisos restantes están en la hoja de notas del archivo.</p>}
      </>}
      <p>La generación del archivo no verifica la ejecución de macros en Excel.</p>
      <button type="button" className="btn btn-primary" onClick={descargar}>
        {archivo.resumen.total_avisos > 0 ? 'Descargar con los avisos indicados' : 'Descargar maestro'}
      </button>
      <button type="button" className="btn btn-outline-secondary ms-2" onClick={() => setArchivo(null)}>Cancelar</button>
    </div>}
  </section>;
}
