import React from 'react';

export default function LayersControlPanel({
    isOpen,
    mapOpacity,
    setMapOpacity,
    selectedProgressiva3D,
    soilData,
    flyToProgressive,
    globeHidden,
    setGlobeHidden
}) {
    if (!isOpen) return null;

    return (
        <aside className="absolute right-0 top-0 w-96 border-l border-white/5 bg-slate-950/40 backdrop-blur-3xl flex flex-col z-40 shrink-0 h-full animate-in slide-in-from-right-full duration-500 ease-out shadow-[-20px_0_40px_rgba(0,0,0,0.5)]">
            <div className="p-4 border-b border-slate-800 bg-slate-950/20">
                <h3 className="text-xs font-black text-slate-400 uppercase tracking-[0.3em]">Opciones Visuales</h3>
            </div>
            <div className="p-4 space-y-5 overflow-y-auto custom-scrollbar">
                <div className="space-y-3">
                    <div className="flex justify-between items-center">
                        <label className="text-xs font-black text-slate-500 uppercase tracking-widest">Terreno Natural</label>
                        <span className="text-blue-400 font-mono text-xs font-bold">{Math.round(mapOpacity * 100)}%</span>
                    </div>
                    <input
                        type="range"
                        min="0"
                        max="1"
                        step="0.01"
                        value={mapOpacity}
                        onChange={(e) => setMapOpacity(parseFloat(e.target.value))}
                        className="w-full h-1 bg-slate-800 rounded-full appearance-none accent-blue-500 cursor-pointer"
                    />
                </div>

                {/* OCULTAR GLOBO: solo proyecto */}
                <div className={`p-4 rounded-2xl border transition-all duration-500 ${globeHidden ? 'bg-amber-500/5 border-amber-400/20 shadow-inner shadow-amber-500/5' : 'bg-slate-800/10 border-slate-800'}`}>
                    <div className="flex items-center justify-between">
                        <div className="flex items-center gap-3">
                            <div className={`w-8 h-8 rounded-lg flex items-center justify-center ${globeHidden ? 'bg-amber-500/15 text-amber-300' : 'bg-slate-800 text-slate-600'}`}>
                                <i className={`fa-solid ${globeHidden ? 'fa-globe' : 'fa-globe fa-ban'} text-sm`}></i>
                            </div>
                            <div>
                                <span className="block text-xs font-black text-white uppercase tracking-tighter">Ocultar Globo</span>
                                <span className="block text-[10px] font-bold uppercase tracking-widest text-slate-500">
                                    {globeHidden ? 'Solo proyecto visible' : 'Mundo + proyecto'}
                                </span>
                            </div>
                        </div>
                        {/* <label> (no <div>): sin etiqueta asociada, el clic en el switch
                            nunca activaba el checkbox oculto sr-only (bug de los toggles) */}
                        <label className="relative inline-flex items-center cursor-pointer scale-90">
                            <input
                                type="checkbox"
                                checked={globeHidden}
                                onChange={(e) => setGlobeHidden(e.target.checked)}
                                className="sr-only peer"
                            />
                            <div className="w-10 h-5 bg-slate-700 peer-checked:bg-amber-500 rounded-full after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:rounded-full after:h-4 after:w-4 after:transition-all peer-checked:after:translate-x-5 shadow-inner"></div>
                        </label>
                    </div>
                    <p className="text-[10px] text-slate-500 italic leading-relaxed mt-3">
                        Oculta el planeta: permanecen la malla LandXML, el trazado y las progresivas. Útil para enfocar una sola capa sin interferencias.
                    </p>
                </div>

                <div className="space-y-3 pt-4 border-t border-slate-800">
                    <h4 className="text-xs font-black text-slate-500 uppercase tracking-widest">Exploración de Calicatas</h4>

                    {/* ── DETALLE DE LA PROGRESIVA SELECCIONADA (estilo dashboard) ── */}
                    {selectedProgressiva3D && (() => {
                        const p = selectedProgressiva3D;
                        return (
                            <div className="bg-slate-900/60 border border-cyan-500/30 rounded-xl p-3 space-y-3">
                                <div className="flex items-center justify-between">
                                    <span className="text-sm font-black text-white uppercase tracking-tight truncate">{p.nombre}</span>
                                    <span className="text-[10px] font-black px-2 py-0.5 rounded-full bg-cyan-500/15 text-cyan-300 border border-cyan-400/30 shrink-0">
                                        ACTIVA
                                    </span>
                                </div>

                                <div className="grid grid-cols-2 gap-2">
                                    <div className="bg-slate-950/50 border border-slate-800 rounded-lg px-2.5 py-1.5">
                                        <p className="text-[9px] font-bold text-slate-500 uppercase tracking-widest">Lado</p>
                                        <p className="text-[11px] font-black text-white truncate">{p.lado || 'S/D'}</p>
                                    </div>
                                    <div className="bg-slate-950/50 border border-slate-800 rounded-lg px-2.5 py-1.5">
                                        <p className="text-[9px] font-bold text-slate-500 uppercase tracking-widest">Estratos</p>
                                        <p className="text-[11px] font-black text-white">{(p.estratos || []).length} Reg.</p>
                                    </div>
                                </div>

                                {(p.coordenada_este || p.coordenada_norte) && (
                                    <div className="bg-slate-950/50 border border-slate-800 rounded-lg px-2.5 py-1.5 grid grid-cols-2 gap-2">
                                        <div>
                                            <p className="text-[9px] font-bold text-slate-500 uppercase tracking-widest">Este (X)</p>
                                            <p className="text-[11px] font-black text-blue-300 truncate">{p.coordenada_este}</p>
                                        </div>
                                        <div>
                                            <p className="text-[9px] font-bold text-slate-500 uppercase tracking-widest">Norte (Y)</p>
                                            <p className="text-[11px] font-black text-blue-300 truncate">{p.coordenada_norte}</p>
                                        </div>
                                    </div>
                                )}

                                {p.codigo && (
                                    <div className="bg-slate-950/50 border border-slate-800 rounded-lg px-2.5 py-1.5">
                                        <p className="text-[9px] font-bold text-slate-500 uppercase tracking-widest">Descripción</p>
                                        <p className="text-[11px] font-black text-white truncate">{p.codigo}</p>
                                    </div>
                                )}

                                {(p.estratos || []).length > 0 && (
                                    <div>
                                        <p className="text-[10px] font-black text-slate-400 uppercase tracking-widest mb-2">
                                            <i className="fa-solid fa-bars-staggered mr-1.5"></i>Perfil Estratigráfico
                                        </p>
                                        <div className="space-y-2">
                                            {p.estratos.map((e, i) => (
                                                <div key={i} className="flex items-stretch gap-2">
                                                    <span
                                                        className="w-2 rounded-full shrink-0"
                                                        style={{ backgroundColor: e.nlp_color_hex || '#858585' }}
                                                    ></span>
                                                    <div className="min-w-0">
                                                        <p className="text-[10px] font-black text-blue-300 leading-tight">
                                                            m - {e.cota_final}m
                                                        </p>
                                                        <p className="text-[11px] font-bold text-white leading-snug truncate" title={e.nombre || ''}>
                                                            {e.nombre || 'Estrato'}
                                                        </p>
                                                        {e.descripcion && (
                                                            <p className="text-[10px] text-slate-400 leading-snug">{e.descripcion}</p>
                                                        )}
                                                    </div>
                                                </div>
                                            ))}
                                        </div>
                                    </div>
                                )}
                            </div>
                        );
                    })()}

                    <div className="space-y-2 max-h-96 overflow-y-auto pr-2 custom-scrollbar">
                        {((soilData?.progresivas || []).filter(p => p.estratos && p.estratos.length > 0)).length === 0 ? (
                            <div className="p-10 text-center opacity-40">
                                <i className="fa-solid fa-location-dot text-2xl mb-2"></i>
                                <p className="text-[11px] font-bold uppercase tracking-tighter leading-none">No hay puntos con estratos</p>
                            </div>
                        ) : (
                            soilData.progresivas
                                .filter(p => p.estratos && p.estratos.length > 0)
                                .sort((a, b) => a.nombre.localeCompare(b.nombre))
                                .map(p => {
                                    const hasCoords = p.coordenada_este && p.coordenada_norte;
                                    const hasData = p.estratos && p.estratos.length > 0;
                                    const isDisabled = !hasCoords || !hasData;

                                    return (
                                        <div
                                            key={p.id}
                                            onClick={() => !isDisabled && flyToProgressive && flyToProgressive(p)}
                                            className={`group p-3 rounded-xl border transition-all flex items-center justify-between ${isDisabled
                                                ? 'bg-slate-900/40 border-slate-800/50 opacity-40 cursor-not-allowed'
                                                : selectedProgressiva3D?.id === p.id
                                                    ? 'bg-cyan-500/10 border-cyan-400/40 shadow-[0_0_18px_rgba(34,211,238,0.12)] cursor-pointer'
                                                    : 'bg-slate-800/30 border-slate-800 hover:border-blue-500/50 hover:bg-blue-600/5 cursor-pointer shadow-sm'
                                                }`}
                                        >
                                            <div className="flex items-center gap-2 overflow-hidden">
                                                <div className={`w-1.5 h-1.5 rounded-full shrink-0 ${isDisabled ? 'bg-slate-600' : 'bg-blue-500 shadow-[0_0_8px_rgba(59,130,246,0.5)]'
                                                    }`}></div>
                                                <span className={`text-[11px] font-bold transition-colors uppercase tracking-tight truncate ${isDisabled ? 'text-slate-500' : 'text-slate-300 group-hover:text-white'
                                                    }`}>{p.nombre}</span>
                                            </div>
                                            {!isDisabled && (
                                                <i className="fa-solid fa-location-crosshairs text-[11px] text-slate-600 group-hover:text-blue-400 transition-colors"></i>
                                            )}
                                        </div>
                                    );
                                })
                        )}
                    </div>
                </div>
            </div>
        </aside>
    );
}
