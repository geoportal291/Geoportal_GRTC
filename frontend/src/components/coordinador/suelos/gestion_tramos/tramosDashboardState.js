export function getProjectTramos(tramos, projectId) {
  if (!projectId) return [];
  return tramos.filter(tramo => String(tramo.proyecto_id) === String(projectId)).slice().sort((a, b) => {
    const dateA = Date.parse(a.creado_en || a.created_at || a.fecha_creacion || '');
    const dateB = Date.parse(b.creado_en || b.created_at || b.fecha_creacion || '');
    if (Number.isFinite(dateA) && Number.isFinite(dateB) && dateA !== dateB) return dateA - dateB;
    return String(a.id).localeCompare(String(b.id), undefined, { numeric: true });
  });
}

export function getSelectedTramo(tramos, selection, projectId) {
  return tramos.find(tramo => selection?.projectId === String(projectId) && String(tramo.id) === selection.id) || tramos[0] || null;
}
