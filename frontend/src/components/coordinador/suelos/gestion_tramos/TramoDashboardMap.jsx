import React, { useEffect, useMemo, useRef, useState } from 'react';
import axiosInstance from '../../../../api/axios';
import SuelosMap from '../mapa/SuelosMap';

const EMPTY_POINTS = [];

// La ficha y el mapa comparten este resultado; nunca reutiliza puntos de otro tramo.
export default function TramoDashboardMap({ tramo, projectId, refreshKey = 0, onProgresivasCount }) {
  const [data, setData] = useState({ key: null, points: EMPTY_POINTS, loading: false, error: false });
  const [retry, setRetry] = useState(0);
  const countCallback = useRef(onProgresivasCount);
  countCallback.current = onProgresivasCount;
  const requestKey = `${projectId || ''}:${tramo?.id || ''}:${refreshKey}:${retry}`;
  const trazadoIds = useMemo(() => tramo?.kml_trazado_id ? [tramo.kml_trazado_id] : [], [tramo?.kml_trazado_id]);
  const puntosIds = useMemo(() => tramo?.kml_puntos_id ? [tramo.kml_puntos_id] : [], [tramo?.kml_puntos_id]);

  useEffect(() => {
    if (!tramo?.id) return undefined;
    const controller = new AbortController();
    setData({ key: requestKey, points: EMPTY_POINTS, loading: true, error: false });
    countCallback.current?.(null);
    axiosInstance.get(`/api/progresivas/${tramo.id}/children/all`, { signal: controller.signal })
      .then(({ data: response }) => {
        if (controller.signal.aborted) return;
        const points = Array.isArray(response) ? response : response?.children;
        if (!Array.isArray(points)) throw new Error('Respuesta de progresivas inválida');
        setData({ key: requestKey, points, loading: false, error: false });
        countCallback.current?.(points.length);
      })
      .catch(() => {
        if (!controller.signal.aborted) setData({ key: requestKey, points: EMPTY_POINTS, loading: false, error: true });
      });
    return () => controller.abort();
  }, [tramo?.id, requestKey]);

  if (!tramo) return <div className="tramos-dashboard-map-state" role="status">Selecciona un tramo para explorar su ubicación.</div>;
  const current = data.key === requestKey;
  const loading = !current || data.loading;
  const points = current ? data.points : EMPTY_POINTS;
  return (
    <div className="tramos-dashboard-map-canvas" style={{ height: '100%', position: 'relative' }}>
      <SuelosMap
        key={`${projectId || ''}:${tramo.id}:${refreshKey}`}
        layerContext="gestion-tramos-dashboard"
        progresivasData={points}
        trazadoIds={trazadoIds}
        puntosIds={puntosIds}
        defaultZone={tramo.linea}
        hideToolbar
        readOnly
        fitToData
        minZoom={3}
        style={{ height: '100%', width: '100%' }}
      />
      {loading && <div className="tramos-dashboard-map-state" role="status">Cargando progresivas del tramo…</div>}
      {current && data.error && <div className="tramos-dashboard-map-state" role="alert">
        No se pudieron cargar las progresivas. <button type="button" onClick={() => setRetry(value => value + 1)}>Reintentar</button>
      </div>}
      {current && !loading && !data.error && points.length === 0 && !trazadoIds.length && !puntosIds.length &&
        <div className="tramos-dashboard-map-state" role="status">Este tramo todavía no tiene progresivas ni trazado geográfico.</div>}
    </div>
  );
}
