import React, { useMemo, useState } from 'react';

/**
 * EnsayosPopup
 * Ventana emergente flotante (esquina superior izquierda del mapa 3D) con los
 * ensayos de la progresiva seleccionada, organizados en PESTAÑAS POR ESTRATO
 * (mismo orden que el perfil estratigráfico) y los RESULTADOS de cada ensayo.
 * La resolución de valores replica ResultadosBrevesModal del dashboard:
 *   resultado (persistido) → datos_formulario (inputs) → raíz del ensayo.
 */
const getNested = (obj, path) => (
    path ? path.split('.').reduce((acc, part) => (acc && acc[part] !== undefined ? acc[part] : undefined), obj) : undefined
);

const resolverValor = (ensayo, searchPath) => {
    const cleanResult = searchPath.replace(/^results\./, '');
    let value = getNested(ensayo.resultado, cleanResult);
    if (value === undefined) value = getNested(ensayo.datos_formulario, searchPath.replace(/^tables\./, ''));
    if (value === undefined) value = getNested(ensayo.datos_formulario, searchPath);
    if (value === undefined) value = getNested(ensayo, searchPath);
    return value;
};

const parseConfig = (cfg) => {
    if (!cfg) return null;
    if (typeof cfg === 'string') {
        try { return JSON.parse(cfg); } catch (e) { return null; }
    }
    return cfg;
};

export default function EnsayosPopup({ progresiva, ensayos = [], onEstratoSeleccionado, onClose }) {
    const [tabIdx, setTabIdx] = useState(0);
    const [ensayoId, setEnsayoId] = useState(null);

    // Ensayos de ESTA progresiva (emparejamiento robusto: id normalizado o nombre)
    const lista = useMemo(() => (
        (ensayos || []).filter(e => {
            const porId = e.progresiva_id != null && progresiva?.id != null
                && Number(e.progresiva_id) === Number(progresiva.id);
            const porNombre = e.progresiva && progresiva?.nombre
                && String(e.progresiva).trim() === String(progresiva.nombre).trim();
            return porId || porNombre;
        })
    ), [ensayos, progresiva]);

    // Pestañas: una por estrato del perfil (mismo orden y color), solo las que tienen ensayos
    const tabs = useMemo(() => {
        // indice = posición del estrato en progresiva.estratos (coincide con el id de entidad 3D)
        const estratos = (progresiva?.estratos || [])
            .map((e, indice) => ({ ...e, indice }))
            .sort((a, b) => (a.orden ?? 0) - (b.orden ?? 0));

        const tabsPorEstrato = estratos
            .map(e => ({
                clave: `E${e.id}`,
                indice: e.indice,
                nombre: e.nombre || `Estrato ${e.orden ?? ''}`,
                color: e.nlp_color_hex || '#858585',
                ensayos: lista.filter(en => en.estrato_id === e.id)
            }))
            .filter(t => t.ensayos.length > 0);

        // Ensayos huérfanos (estrato no presente en el perfil): pestaña "Otros"
        const idsConocidos = new Set(estratos.map(e => e.id));
        const huerfanos = lista.filter(en => !idsConocidos.has(en.estrato_id));
        if (huerfanos.length > 0) {
            tabsPorEstrato.push({ clave: 'otros', indice: null, nombre: 'Otros', color: '#64748b', ensayos: huerfanos });
        }
        return tabsPorEstrato;
    }, [lista, progresiva]);

    const tabActivo = tabs.length > 0 ? tabs[Math.min(tabIdx, tabs.length - 1)] : null;
    const ensayoActivo = tabActivo
        ? (tabActivo.ensayos.find(e => e.id === ensayoId) || tabActivo.ensayos[0] || null)
        : null;
    const config = parseConfig(ensayoActivo?.results_config);

    if (!progresiva) return null;

    return (
        <div className="absolute top-4 left-4 z-30 w-[320px] max-h-[75vh] flex flex-col bg-slate-950/90 backdrop-blur-xl border border-slate-700 rounded-2xl shadow-[0_20px_50px_rgba(0,0,0,0.7)] overflow-hidden">
            {/* Encabezado */}
            <div className="flex items-center justify-between px-4 py-2.5 border-b border-slate-800 bg-slate-900/60">
                <div className="flex items-center gap-2 overflow-hidden">
                    <i className="fa-solid fa-flask-vial text-blue-400 text-xs"></i>
                    <span className="text-xs font-black text-white uppercase tracking-wider truncate">
                        Ensayos: {progresiva.nombre}
                    </span>
                </div>
                <button
                    onClick={onClose}
                    className="w-6 h-6 rounded-md flex items-center justify-center text-slate-400 hover:text-white hover:bg-slate-800 transition-colors shrink-0"
                    title="Cerrar"
                >
                    <i className="fa-solid fa-xmark text-sm"></i>
                </button>
            </div>

            {/* Sin ensayos */}
            {lista.length === 0 && (
                <div className="p-5 text-center">
                    <i className="fa-solid fa-clipboard-question text-slate-700 text-2xl mb-2"></i>
                    <p className="text-[11px] text-slate-500 font-bold uppercase tracking-wide">
                        Sin ensayos registrados para esta progresiva
                    </p>
                </div>
            )}

            {/* Pestañas por estrato */}
            {tabs.length > 1 && (
                <div className="flex overflow-x-auto custom-scrollbar border-b border-slate-800 bg-slate-900/40">
                    {tabs.map((tab, i) => {
                        const esActivo = i === Math.min(tabIdx, tabs.length - 1);
                        return (
                            <button
                                key={tab.clave}
                                onClick={() => {
                                    setTabIdx(i);
                                    setEnsayoId(null);
                                    if (tab.indice != null && onEstratoSeleccionado) {
                                        onEstratoSeleccionado(tab.indice);
                                    }
                                }}
                                className={`flex items-center gap-1.5 px-3 py-2 text-[10px] font-black uppercase tracking-wide whitespace-nowrap border-b-2 transition-colors ${esActivo
                                    ? 'border-blue-400 text-white bg-slate-900/60'
                                    : 'border-transparent text-slate-500 hover:text-slate-300'
                                    }`}
                                title={tab.nombre}
                            >
                                <span className="w-2 h-2 rounded-full shrink-0" style={{ backgroundColor: tab.color }}></span>
                                <span className="truncate max-w-[110px]">{tab.nombre}</span>
                            </button>
                        );
                    })}
                </div>
            )}

            {/* Lista de ensayos del estrato activo (sin código: solo el tipo) */}
            {tabActivo && (
                <div className="px-3 pt-3 space-y-1.5">
                    {tabActivo.ensayos.map((ensayo) => {
                        const esActivo = ensayoActivo?.id === ensayo.id;
                        return (
                            <button
                                key={ensayo.id}
                                onClick={() => setEnsayoId(ensayo.id)}
                                className={`w-full text-left px-3 py-2 rounded-lg border transition-all text-[11px] font-bold uppercase tracking-wide flex items-center gap-2 ${esActivo
                                    ? 'bg-blue-600/20 border-blue-500/50 text-white'
                                    : 'bg-slate-900/60 border-slate-800 text-slate-400 hover:border-blue-500/40 hover:text-white'
                                    }`}
                            >
                                <i className={`fa-solid fa-file-lines text-[10px] ${esActivo ? 'text-blue-400' : 'text-slate-600'}`}></i>
                                <span className="truncate flex-1">
                                    {ensayo.tipo_ensayo_descripcion || ensayo.nombre_ensayo || 'Ensayo'}
                                </span>
                            </button>
                        );
                    })}
                </div>
            )}

            {/* Resultados del ensayo activo */}
            {ensayoActivo && (
                <div className="px-4 py-3 overflow-y-auto custom-scrollbar">
                    {config?.groups?.length > 0 ? (
                        config.groups.map((group, gIdx) => {
                            const resultsKey = group.data_source_key || config.data_source_key;
                            return (
                                <div key={gIdx} className="mb-3 last:mb-0">
                                    {group.title && (
                                        <p className="text-[10px] font-black text-slate-500 uppercase tracking-widest mb-1.5">
                                            {group.title}
                                        </p>
                                    )}
                                    <div className="grid grid-cols-2 gap-1.5">
                                        {(group.fields || []).map((field, fIdx) => {
                                            const searchPath = resultsKey ? `${resultsKey}.${field.name}` : field.name;
                                            const value = resolverValor(ensayoActivo, searchPath);
                                            const mostrado = value !== undefined && value !== null
                                                ? (typeof value === 'number' && field.digits !== undefined ? value.toFixed(field.digits) : String(value))
                                                : 'N/A';
                                            return (
                                                <div key={fIdx} className="bg-slate-900/70 border border-slate-800 rounded-lg px-2.5 py-1.5 overflow-hidden">
                                                    <p className="text-[9px] font-bold text-slate-500 uppercase tracking-wide truncate" title={field.label}>
                                                        {field.label}
                                                    </p>
                                                    <p className="text-xs font-black text-blue-300 truncate" title={mostrado}>
                                                        {mostrado}
                                                    </p>
                                                </div>
                                            );
                                        })}
                                    </div>
                                </div>
                            );
                        })
                    ) : (
                        <div className="bg-slate-900/70 border border-slate-800 rounded-lg px-3 py-2">
                            <p className="text-[10px] text-slate-500 font-bold uppercase tracking-wide">
                                Sin configuración de resultados breves para este tipo de ensayo
                            </p>
                        </div>
                    )}
                </div>
            )}
        </div>
    );
}
