import { useEffect, useMemo, useRef, useState, useCallback } from 'react';
import axios from 'axios';
import { createProgresivasPageLoader } from './progresivasPageLoader';

export default function useProgresivasPages({ apiUrl, projectId, tramoId, page, search, limit, getAuthHeaders }) {
  const [revision, setRevision] = useState(0);
  const [state, setState] = useState({ key: null, rows: [], total: 0, loading: false, error: null });
  const previousSearch = useRef(search);
  const key = JSON.stringify([projectId, tramoId, page, search, revision]);
  const context = JSON.stringify([projectId, tramoId]);
  const loader = useMemo(() => createProgresivasPageLoader(async (params, signal) => {
    const response = await axios.get(`${apiUrl}/api/progresivas/${params.tramoId}/children`, {
      headers: getAuthHeaders(), signal, params: { page: params.page, limit, search: params.search }
    });
    return { rows: Array.isArray(response.data.data) ? response.data.data : [], total: Number(response.data.total) || 0 };
  }), [apiUrl, getAuthHeaders, limit]);
  useEffect(() => {
    loader.invalidate();
  }, [loader, projectId]);
  useEffect(() => {
    if (!tramoId) { loader.cancel(); return undefined; }
    let active = true;
    const delay = previousSearch.current !== search ? 250 : 0;
    previousSearch.current = search;
    setState(previous => ({ ...previous, loading: true, error: null }));
    const timer = setTimeout(async () => {
      try {
        const result = await loader.load(key, { tramoId, page, search });
        if (active && !result.cancelled) setState({ key, context, page, ...result.data, loading: false, error: null });
      } catch (error) {
        if (active) setState(previous => ({ ...previous, key, loading: false, error: error.response?.data?.error || error.message }));
      }
    }, delay);
    return () => { active = false; clearTimeout(timer); loader.cancel(); };
  }, [loader, key, context, tramoId, page, search]);
  const invalidate = useCallback(() => { loader.invalidate(); setRevision(value => value + 1); }, [loader]);
  return { ...state, rows: state.context === context ? state.rows : [], total: state.context === context ? state.total : 0, loading: Boolean(tramoId) && (state.loading || state.key !== key), invalidate };
}
