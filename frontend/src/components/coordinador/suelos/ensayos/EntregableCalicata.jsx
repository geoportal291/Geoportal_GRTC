import React, { useEffect, useRef, useState } from "react";
import axios from "axios";
import { useParams } from "react-router-dom";
import { useAuth } from "../../../../data/contexts/AuthContext";
import VisorResultados from "./secciones/VisorResultados";
import VisorGraficos from "./secciones/VisorGraficos";
import CBRVariantePanel from "./CBRVariantePanel";
import { esVarianteCBR } from "./cbrVariantes";
import "./EntregableCalicata.css";

const filasFicha = (value, prefix = "") => Object.entries(value || {}).flatMap(([key, entry]) => {
  const label = `${prefix}${key.replace(/_/g, " ")}`;
  if (entry && typeof entry === "object" && !Array.isArray(entry)) return filasFicha(entry, `${label} / `);
  return [[label, entry == null ? "N/D" : Array.isArray(entry) ? entry.join(", ") : String(entry)]];
});

export default function EntregableCalicata() {
  const { progresivaId } = useParams();
  const { user } = useAuth();
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [imagenesPendientes, setImagenesPendientes] = useState(0);
  const [imagenesFallidas, setImagenesFallidas] = useState(0);
  const [graficosListos, setGraficosListos] = useState(false);
  const [descargandoExcel, setDescargandoExcel] = useState(false);
  const [errorDescarga, setErrorDescarga] = useState("");
  const informeRef = useRef(null);
  const api = process.env.REACT_APP_API_BASE || "";

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError("");
    axios.get(`${api}/api/progresivas/${progresivaId}/entregable-suelos`, {
      headers: { Authorization: `Bearer ${user?.token}` }, signal: controller.signal,
    }).then(({ data: payload }) => {
      setData(payload);
      setImagenesPendientes(payload.fotos?.length || 0);
      setImagenesFallidas(0);
    }).catch((err) => {
      if (!axios.isCancel(err)) setError(err.response?.data?.error || "No se pudo cargar el entregable.");
    }).finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [api, progresivaId, user?.token]);

  useEffect(() => {
    if (!data || !informeRef.current) return;
    const root = informeRef.current;
    const revisar = () => {
      const canvases = Array.from(root.querySelectorAll(".canvas-print-target"));
      setGraficosListos(canvases.every((canvas) => {
        const image = canvas.parentElement.querySelector(".img-print-source");
        return image?.complete && image.naturalWidth > 0;
      }));
    };
    const observer = new MutationObserver(revisar);
    observer.observe(root, { childList: true, subtree: true, attributes: true });
    root.addEventListener("load", revisar, true);
    revisar();
    return () => { observer.disconnect(); root.removeEventListener("load", revisar, true); };
  }, [data]);

  if (loading) return <p role="status">Cargando informe completo de la calicata…</p>;
  if (error) return <div role="alert">{error}</div>;
  if (!data) return null;
  const progresiva = data.progresiva || {};
  const imageComplete = (failed = false) => {
    setImagenesPendientes((count) => Math.max(0, count - 1));
    if (failed) setImagenesFallidas((count) => count + 1);
  };
  const descargarExcel = async () => {
    setDescargandoExcel(true);
    setErrorDescarga("");
    try {
      const response = await axios.get(`${api}/api/progresivas/${progresivaId}/entregable-suelos/excel`, {
        headers: { Authorization: `Bearer ${user?.token}` }, responseType: "blob",
      });
      const url = URL.createObjectURL(response.data);
      const enlace = document.createElement("a");
      enlace.href = url;
      enlace.download = `Ficha_completa_calicata_${progresivaId}.xlsx`;
      document.body.appendChild(enlace);
      enlace.click();
      enlace.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (err) {
      let mensaje = err.response?.status === 429
        ? "Hay otro informe en generación. Intenta nuevamente en unos momentos."
        : err.response?.status === 502
          ? "No se pudo generar el Excel. Intenta nuevamente o revisa los datos de la calicata."
          : "No se pudo descargar el Excel completo.";
      if (err.response?.data instanceof Blob) {
        try { mensaje = JSON.parse(await err.response.data.text()).error || mensaje; } catch (_) { /* Mantener mensaje legible. */ }
      }
      setErrorDescarga(mensaje);
    } finally {
      setDescargandoExcel(false);
    }
  };

  return (
    <main className="entregable-calicata" ref={informeRef}>
      <div className="entregable-toolbar">
        <button type="button" onClick={() => window.history.back()}>Volver</button>
        <button type="button" onClick={descargarExcel} disabled={descargandoExcel}>
          {descargandoExcel ? "Generando Excel…" : "Descargar ficha completa Excel"}
        </button>
        <button type="button" onClick={() => window.print()} disabled={imagenesPendientes > 0 || !graficosListos}>
          Imprimir / Guardar PDF
        </button>
        <p>El informe reúne los datos guardados. Selecciona “Guardar como PDF” en la ventana de impresión.</p>
        {errorDescarga && <p role="alert">{errorDescarga}</p>}
        {imagenesPendientes > 0 && <p role="status">Cargando fotografías…</p>}
        {!graficosListos && <p role="status">Preparando gráficos para impresión…</p>}
        {imagenesFallidas > 0 && <p role="alert">{imagenesFallidas} fotografía(s) no pudieron cargarse. Verifica las imágenes antes de entregar el informe.</p>}
      </div>
      <header>
        <h1>Informe de Mecánica de Suelos</h1>
        <h2>{progresiva.nombre || progresiva.codigo || `Calicata ${progresivaId}`}</h2>
        <p>{progresiva.proyecto_nombre} {progresiva.tramo_nombre}</p>
        <p>Calicata: {progresiva.calicata || progresiva.codigo_calicata || "Sin identificar"}</p>
      </header>
      {data.advertencias?.map((warning, index) => <p role="status" key={index}>{warning}</p>)}
      <section>
        <h2>Resumen de estratos y ensayos</h2>
        <table>
          <thead><tr><th>Estrato</th><th>Profundidad (m)</th><th>Ensayos</th></tr></thead>
          <tbody>{data.estratos?.map((estrato) => (
            <tr key={estrato.id}><td>{estrato.nombre || estrato.descripcion || estrato.id}</td>
              <td>{estrato.profundidad_desde ?? "N/D"} – {estrato.profundidad_hasta ?? "N/D"}</td>
              <td>{estrato.ensayos?.map((ensayo) => ensayo.tipo_ensayo_descripcion || ensayo.config_key).join(", ") || "Sin ensayos"}</td>
            </tr>
          ))}</tbody>
        </table>
      </section>
      {data.estratos?.map((estrato) => (
        <section key={estrato.id} className="entregable-estrato">
          <h2>Estrato: {estrato.nombre || estrato.descripcion || estrato.id}</h2>
          <p>Profundidad: {estrato.profundidad_desde ?? "N/D"} – {estrato.profundidad_hasta ?? "N/D"} m</p>
          {estrato.ficha && <table><tbody>{filasFicha(estrato.ficha.resultados).map(([key, value]) => (
            <tr key={key}><th>{key}</th><td>{value}</td></tr>
          ))}</tbody></table>}
          {estrato.ficha?.advertencias?.map((warning, index) => <p key={index} role="status">{warning}</p>)}
          {estrato.ensayos?.map((ensayo) => (
            <article key={ensayo.id} className="entregable-ensayo">
              <h3>{ensayo.tipo_ensayo_descripcion || ensayo.config_key} · Ensayo #{ensayo.id}</h3>
              {ensayo.config?.tableConfig?.procedimiento_cbr_variantes && esVarianteCBR(ensayo.datos_ensayo) && <p>Código: {ensayo.codigo_ensayo || ensayo.id} · Calicata: {progresiva.calicata || progresiva.codigo || 'Pendiente'} · Estrato: {estrato.nombre || estrato.id}.</p>}
              {ensayo.config?.tableConfig?.procedimiento_cbr_variantes && esVarianteCBR(ensayo.datos_ensayo) ? (
                <CBRVariantePanel data={ensayo.datos_ensayo || {}} soloResultados />
              ) : <VisorResultados config={ensayo.config?.resultsConfig} data={ensayo.resultado || {}} />}
              {!(ensayo.config?.tableConfig?.procedimiento_cbr_variantes && esVarianteCBR(ensayo.datos_ensayo)) && ensayo.config?.graficosConfig && <VisorGraficos isPrintMode graficosConfig={ensayo.config.graficosConfig}
                resultados={ensayo.resultado || {}} formData={ensayo.datos_ensayo || {}} tableConfig={ensayo.config.tableConfig} />}
            </article>
          ))}
        </section>
      ))}
      <section className="entregable-fotos">
        <h2>Registro fotográfico</h2>
        {!data.fotos?.length && <p>No hay fotografías asociadas.</p>}
        {data.fotos?.map((foto, index) => (
          <figure key={`${foto.url}-${index}`}><img src={foto.url?.startsWith("/") ? `${api}${foto.url}` : foto.url}
            alt={foto.descripcion || foto.nombre || `Fotografía ${index + 1}`} onLoad={() => imageComplete()} onError={() => imageComplete(true)} />
            <figcaption>{foto.descripcion || foto.nombre || `Fotografía ${index + 1}`}</figcaption>
          </figure>
        ))}
      </section>
    </main>
  );
}
