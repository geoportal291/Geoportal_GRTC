// Uso: GRTC_NODE_MODULES=<dependencias/node/node_modules> node verificar_campo.mjs
// No ejecuta Excel ni VBA y no altera las plantillas.
import { createRequire } from 'node:module';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
if (!process.env.GRTC_NODE_MODULES) throw Error('Defina GRTC_NODE_MODULES con las dependencias de workspace');
const require = createRequire(path.join(process.env.GRTC_NODE_MODULES,'../verificar.cjs'));
const { FileBlob, SpreadsheetFile }=require('@oai/artifact-tool');
const dir=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../../backend/templates/base');
for(const key of ['cono_arena','lwd']) {
    const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(path.join(dir,`base_${key}.xlsx`)));
    const ws=wb.worksheets.getItem('Reporte');
    if(key==='cono_arena') {
        ws.getRange('H19:H29').values=[[8000],[1000],[4000],[1000],[2500],[1000],[4180],[20],[130],[120],[2]];
        wb.recalculate();
        if(Math.abs(ws.getRange('H38').values[0][0]-95)>1e-9) throw Error('Compactación distinta de 95%');
        ws.getRange('H24').values=[[0]]; wb.recalculate();
        const invalid=ws.getRange('H38').values[0][0];
        if(invalid!==null&&invalid!=='') throw Error('Volumen inválido produce compactación');
        ws.getRange('H24').values=[[1000]];
        ws.getRange('H29').values=[[1.9]]; wb.recalculate();
        if(Math.abs(ws.getRange('H38').values[0][0]-100)>1e-9) throw Error('MDS editada no recalcula');
    } else {
        ws.getRange('H19:H20').values=[[150],[0.717]];
        ws.getRange('D24:D28').values=[[1],[2],[0],[-1],[null]];
        wb.recalculate();
        if(Math.abs(ws.getRange('H32').values[0][0]-120.99375)>1e-9||ws.getRange('H31').values[0][0]!==2) throw Error('Promedio LWD incorrecto');
        ws.getRange('H20').values=[[0]]; wb.recalculate();
        if(ws.getRange('H31').values[0][0]!==0) throw Error('Tensión inválida cuenta mediciones');
    }
    console.log(`OK ${key}: cálculo, edición y datos inválidos`);
}
