import React, { useEffect, useRef, useState } from 'react';
import axios from 'axios';

export default function KmlImportsPanel({ apiUrl, tramoId, getAuthHeaders, refreshKey = 0, onChanged }) {
  const [revision, setRevision] = useState(0);
  const [data, setData] = useState({ imports: [], loading: true, error: null, canManage: false });
  const [preview, setPreview] = useState(null);
  const [busy, setBusy] = useState(false);
  const [consent, setConsent] = useState(false);
  const actionRequest = useRef(null);
  const mounted = useRef(false);
  const generation = useRef(0);
  const [resultMessage, setResultMessage] = useState('');
  const [backupId, setBackupId] = useState(null);
  const [downloading, setDownloading] = useState(false);
  const base = `${apiUrl}/api/progresivas/${tramoId}/kml-imports`;
  useEffect(() => { setResultMessage(''); setBackupId(null); setDownloading(false); }, [base]);
  useEffect(() => {
    const controller = new AbortController();
    mounted.current = true;
    generation.current += 1;
    setBusy(false);
    setData({ imports: [], loading: true, error: null, canManage: false });
    setPreview(null);
    setConsent(false);
    axios.get(base, { headers: getAuthHeaders(), signal: controller.signal }).then(({ data: response }) => {
      if (!controller.signal.aborted) setData({ imports: Array.isArray(response.imports) ? response.imports : [], canManage: Boolean(response.canManage), loading: false, error: null });
    }).catch(error => { if (!controller.signal.aborted) setData(previous => ({ ...previous, loading: false, error: error.response?.data?.error || error.message })); });
    return () => { mounted.current = false; controller.abort(); actionRequest.current?.abort(); };
  }, [base, getAuthHeaders, refreshKey, revision]);
  const inspect = async (file) => {
    actionRequest.current?.abort();
    const controller = new AbortController();
    actionRequest.current = controller;
    setBusy(true);
    setData(previous => ({ ...previous, error: null }));
    setConsent(false);
    setPreview(null);
    try {
      const response = await axios.post(`${base}/${encodeURIComponent(file.id)}/preview`, {}, { headers: getAuthHeaders(), signal: controller.signal });
      if (!controller.signal.aborted) setPreview({ ...response.data, importId: file.id });
    } catch (error) { if (!controller.signal.aborted) setData(previous => ({ ...previous, error: error.response?.data?.error || error.message })); }
    finally { if (!controller.signal.aborted) setBusy(false); }
  };
  const retire = async () => {
    if (!preview || !consent || busy || !data.canManage || !(preview.candidateCount > 0)) return;
    setBusy(true);
    const requestGeneration = generation.current;
    try {
      const response = await axios.post(`${base}/${encodeURIComponent(preview.importId)}/retire`, { token: preview.token, confirmed: true, expectedCount: preview.candidateCount }, { headers: getAuthHeaders() });
      if (!mounted.current || requestGeneration !== generation.current) return;
      setResultMessage(`Se retiraron ${response.data.retiredCount} progresivas y se conservaron ${response.data.protectedCount} registros protegidos. El respaldo quedó guardado.`);
      setBackupId(response.data.backupId);
      setRevision(value => value + 1);
      onChanged?.();
    } catch (error) { if (mounted.current && requestGeneration === generation.current) setData(previous => ({ ...previous, error: error.response?.data?.error || error.message })); }
    finally { if (mounted.current && requestGeneration === generation.current) setBusy(false); }
  };
  const downloadBackup = async () => {
    if (!backupId || downloading) return;
    const requestGeneration = generation.current;
    setDownloading(true);
    try {
      const response = await axios.get(`${apiUrl}/api/progresivas/${tramoId}/kml-import-backups/${backupId}`, { headers: getAuthHeaders(), responseType: 'blob' });
      if (!mounted.current || requestGeneration !== generation.current) return;
      const url = URL.createObjectURL(new Blob([response.data], { type: 'application/json' }));
      const anchor = document.createElement('a');
      anchor.href = url;
      anchor.download = `respaldo-kml-tramo-${tramoId}-${backupId}.json`;
      anchor.click();
      setTimeout(() => URL.revokeObjectURL(url), 0);
    } catch (error) { if (mounted.current) setData(previous => ({ ...previous, error: error.response?.data?.error || error.message })); }
    finally { if (mounted.current) setDownloading(false); }
  };
  return <details className="tramos-kml-imports" aria-label="Archivos KML importados">
    <summary className="tramos-kml-imports__heading"><h4>Archivos KML / KMZ importados</h4><span>{data.imports.length ? `${data.imports.length} archivo(s) · ${data.imports[0].filename || 'Ver archivos'}` : 'Ver archivos y origen de las progresivas'}</span></summary>
    {data.loading && <p role="status">Consultando archivos…</p>}
    {resultMessage && <p role="status">{resultMessage}</p>}
    {backupId && <p>Respaldo #{backupId} <button type="button" disabled={downloading} onClick={downloadBackup}>{downloading ? 'Descargando…' : 'Descargar respaldo'}</button></p>}
    {data.error && <p className="tramos-kml-imports__error" role="alert">{data.error} <button type="button" onClick={() => setRevision(value => value + 1)}>Reintentar</button></p>}
    {!data.loading && !data.error && !data.imports.length && <p>No hay archivos registrados en este tramo.</p>}
    <ul className="tramos-kml-imports__list">{data.imports.map(file => <li key={file.id}><div><strong>{file.filename || 'Archivo sin nombre registrado'}</strong><span>{file.createdAt ? new Date(file.createdAt).toLocaleString('es-PE') : 'Fecha no registrada'} · {file.totalPoints ?? '—'} puntos{file.legacy ? ' · Importación anterior' : ''}</span></div>{data.canManage && <button type="button" disabled={busy} onClick={() => inspect(file)}>Revisar retiro</button>}</li>)}</ul>
    {preview && <div className="tramos-kml-imports__preview" role="region" aria-label="Vista previa del retiro">
      <h4>Revisar retiro de {preview.filename || 'archivo importado'}</h4>
      {preview.legacy && <p>Este archivo es anterior al registro de origen. Se conserva cualquier progresiva cuyo origen no pueda comprobarse.</p>}
      <div className="tramos-kml-imports__counts"><span><strong>{preview.candidateCount}</strong> progresivas sin datos para retirar</span><span><strong>{preview.protectedCount}</strong> registros protegidos que se conservarán</span></div>
      <p>Las calicatas con estratos, ensayos o fotos se conservarán. Antes del retiro se guardará un respaldo de los registros afectados. Las coordenadas actualizadas por importaciones anteriores no se revertirán.</p>
      {!!preview.protected?.length && <details><summary>Ver registros protegidos</summary><ul>{preview.protected.slice(0, 100).map(row => <li key={row.id}>{row.codigo || row.nombre}: {(row.reasons || []).join(', ')}</li>)}</ul></details>}
      {!!preview.candidates?.length && <details><summary>Ver progresivas que se retirarán</summary><ul>{preview.candidates.slice(0, 100).map(row => <li key={row.id}>{row.codigo} · {row.nombre}</li>)}</ul></details>}
      <label><input type="checkbox" checked={consent} onChange={event => setConsent(event.target.checked)} disabled={busy} /> Confirmo retirar las {preview.candidateCount} progresivas indicadas y conservar los registros protegidos.</label>
      <div className="tramos-kml-imports__actions"><button type="button" onClick={() => setPreview(null)} disabled={busy}>Cancelar</button><button type="button" className="tramos-kml-imports__retire" disabled={!consent || busy || !preview.token || !(preview.candidateCount > 0)} onClick={retire}>{busy ? 'Procesando…' : `Retirar ${preview.candidateCount} progresivas sin datos`}</button></div>
    </div>}
  </details>;
}
