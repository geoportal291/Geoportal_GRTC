/* eslint-disable no-restricted-globals */
import { create, all } from 'mathjs';
import { evaluarProctorABC } from './proctorABC';
import { calcularCBRVariante, esVarianteCBR } from './cbrVariantes';

const math = create(all);

// --- Funciones de Utilidad (Helpers) ---

// CORRECCIÓN 1: Cambiamos defaultValue de NaN a 0.
// Esto es vital para que sumas acumuladas no se rompan si falta un dato anterior.
function getNestedValue(obj, path, defaultValue = 0) {
    if (typeof path !== 'string' || !path) return defaultValue;
    const keys = path.split('.');
    let current = obj;
    for (const key of keys) {
        if (current === null || typeof current !== 'object') {
            return defaultValue;
        }
        current = current[key];
    }
    // CORRECCIÓN 2: Si el valor es una cadena vacía, null o undefined, devolvemos 0.
    // Esto previene errores cuando el usuario borra un dato del formulario.
    if (current === undefined || current === null || current === "") {
        return defaultValue;
    }
    return current;
}

function setNestedValue(obj, path, value) {
    const keys = path.split('.');
    const lastKey = keys.pop();
    let current = obj;
    for (const key of keys) {
        if (current[key] === null || typeof current[key] !== 'object') {
            current[key] = {};
        }
        current = current[key];
    }
    current[lastKey] = value;
}

function toFiniteNumber(value, defaultValue = 0) {
    const numericValue = Number(value);
    return Number.isFinite(numericValue) ? numericValue : defaultValue;
}

function safeDivide(numerator, denominator, fallback = 0) {
    const safeNumerator = toFiniteNumber(numerator, NaN);
    const safeDenominator = toFiniteNumber(denominator, NaN);

    if (!Number.isFinite(safeNumerator) || !Number.isFinite(safeDenominator) || safeDenominator === 0) {
        return fallback;
    }

    return safeNumerator / safeDenominator;
}

function firstPositive(...values) {
    for (const value of values) {
        const numericValue = toFiniteNumber(value, NaN);
        if (Number.isFinite(numericValue) && numericValue > 0) {
            return numericValue;
        }
    }

    return 0;
}


// --- NUEVO MOTOR DE CÁLCULO "ESTILO EXCEL" ---

function getDependencies(formulaString) {
    const variableRegex = /[a-zA-Z_][a-zA-Z0-9_.]*/g;
    const dependencies = new Set();
    const mathFunctions = new Set(Object.keys(math));
    let match;
    while ((match = variableRegex.exec(formulaString)) !== null) {
        const potentialVar = match[0];
        if (!mathFunctions.has(potentialVar) && isNaN(potentialVar)) {
            dependencies.add(potentialVar);
        }
    }
    return Array.from(dependencies);
}

// --- FUNCIONES MATEMÁTICAS PERSONALIZADAS GENÉRICAS ---

/**
 * Realiza un ajuste cuadrático (y = ax^2 + bx + c) y devuelve el punto máximo (vértice).
 * Esta función es puramente matemática y estocástica, no sabe nada de "Proctor" o "Suelos".
 */
function calcularMaximoCuadratico(xInput, yInput) {
    // Convertir de Matrix de mathjs a Array normal si es necesario
    const xArr = xInput && typeof xInput.toArray === 'function' ? xInput.toArray() : xInput;
    const yArr = yInput && typeof yInput.toArray === 'function' ? yInput.toArray() : yInput;

    // 1. Validación de Vectores Numéricos
    if (!Array.isArray(xArr) || !Array.isArray(yArr)) {
        return { x: 0, y: 0, error: "Inputs must be arrays" };
    }

    // Filtrar pares (x,y) válidos (ambos deben ser números finitos)
    const x = [];
    const y = [];
    for (let i = 0; i < Math.min(xArr.length, yArr.length); i++) {
        const vx = Number(xArr[i]);
        const vy = Number(yArr[i]);
        if (Number.isFinite(vx) && Number.isFinite(vy) && vy !== 0) { // Asumimos 0 como "no dato" en este contexto de usuario
            x.push(vx);
            y.push(vy);
        }
    }

    if (x.length < 3) return { x: 0, y: 0, error: "Insuficientes datos (min 3 puntos)" };

    try {
        // 2. Regresión Cuadrática por Mínimos Cuadrados (Matrix Operations)
        // Modelo: y = c + bx + ax^2
        // Matriz Diseño X = [1, x, x^2]
        const X_data = x.map(val => [1, val, val * val]);

        const X_matrix = math.matrix(X_data);
        const Y_matrix = math.matrix(y);

        // Beta = (X^T * X)^-1 * X^T * Y
        const Xt = math.transpose(X_matrix);
        const XtX = math.multiply(Xt, X_matrix);

        // Resolver sistema
        // Usamos math.lusolve o inversión explícita. Inversión es aceptable para matrices 3x3.
        let Beta;
        try {
            const XtX_inv = math.inv(XtX);
            const XtY = math.multiply(Xt, Y_matrix);
            Beta = math.multiply(XtX_inv, XtY);
        } catch (singular) {
            return { x: 0, y: 0, error: "Singular matrix - puntos alineados o duplicados" };
        }

        const coeffs = Beta.toArray().flat ? Beta.toArray().flat() : Beta.toArray();
        const c = coeffs[0]; // Termino indep
        const b = coeffs[1]; // Coef lineal
        const a = coeffs[2]; // Coef cuadratico

        // 3. Cálculo del Vértice (Máximo/Mínimo)
        // Derivada dy/dx = 2ax + b = 0  =>  x_vertex = -b / (2a)

        if (Math.abs(a) < 1e-10) { // Es prácticamente una recta
            return { x: 0, y: 0, warning: "Tendencia lineal, no hay pico definido" };
        }

        const x_vertex = -b / (2 * a);
        const y_vertex = a * x_vertex * x_vertex + b * x_vertex + c;

        // Metadatos útiles (opcional): 'concavidad': a < 0 ? 'convexa' : 'concava'
        // En ensayos de compactación buscamos una parábola invertida (a < 0).

        const result = {
            x: x_vertex,
            y: y_vertex,
            a: a,
            b: b,
            c: c
        };
        return result;

    } catch (err) {
        return { x: 0, y: 0, error: err.message };
    }
}

/**
 * Realiza una regresión lineal sobre el logaritmo de X: y = m * log10(x) + b
 * Específicamente diseñada para la Curva de Fluidez (Casagrande).
 */
function calcularRegresionLinealLog(xInput, yInput) {
    const xArr = xInput && typeof xInput.toArray === 'function' ? xInput.toArray() : xInput;
    const yArr = yInput && typeof yInput.toArray === 'function' ? yInput.toArray() : yInput;

    if (!Array.isArray(xArr) || !Array.isArray(yArr)) return { m: 0, b: 0, error: "Inputs must be arrays" };

    const validX = [];
    const validY = [];
    for (let i = 0; i < Math.min(xArr.length, yArr.length); i++) {
        const vx = Number(xArr[i]);
        const vy = Number(yArr[i]);
        if (Number.isFinite(vx) && vx > 0 && Number.isFinite(vy) && vy > 0) {
            validX.push(Math.log10(vx));
            validY.push(vy);
        }
    }

    if (validX.length < 2) {
        return {
            m: 0, b: 0, ll_25: 0, puntos_recta: [],
            error: "Se necesitan al menos 2 puntos válidos"
        };
    }

    try {
        // Regresión lineal simple por mínimos cuadrados
        const n = validX.length;
        let sumX = 0, sumY = 0, sumXY = 0, sumXX = 0;
        for (let i = 0; i < n; i++) {
            sumX += validX[i];
            sumY += validY[i];
            sumXY += validX[i] * validY[i];
            sumXX += validX[i] * validX[i];
        }

        const denominator = (n * sumXX - sumX * sumX);
        if (Math.abs(denominator) < 1e-12) return { m: 0, b: 0, error: "Puntos verticales en escala log" };

        const m = (n * sumXY - sumX * sumY) / denominator;
        const b = (sumY - m * sumX) / n;

        // Calculamos el LL exacto a los 25 golpes usando la recta
        const ll_25 = m * Math.log10(25) + b;

        return {
            m,
            b,
            ll_25: Math.round(ll_25 * 100) / 100,
            // Puntos para dibujar la recta de extremo a extremo (10 a 50 golpes)
            puntos_recta: [
                { x: 10, y: Math.round((m * Math.log10(10) + b) * 100) / 100 },
                { x: 50, y: Math.round((m * Math.log10(50) + b) * 100) / 100 }
            ]
        };
    } catch (err) {
        return { m: 0, b: 0, error: err.message };
    }
}

/**
 * Curva Proctor bajo criterio de comparación PROVISIONAL (pendiente de aprobación
 * por el laboratorio): cúbica de cuatro probetas y grilla de 201 humedades,
 * extendida 5% por extremo como el generador individual histórico.
 * Nunca extrapola un MDS/OCH desde mediciones incompletas, repetidas o desde
 * el extremo del dominio; el ajuste definitivo debe validarse con laboratorio.
 * Devuelve { x (OCH), y (MDS), a0..a3, puntos[] } — x/y compatibles con
 * regresion_cuadratica para results.curva.
 */
export function proctorMtc(xInput, yInput) {
    const xArr = xInput && typeof xInput.toArray === 'function' ? xInput.toArray() : xInput;
    const yArr = yInput && typeof yInput.toArray === 'function' ? yInput.toArray() : yInput;

    const invalido = (error) => ({ x: null, y: null, error, puntos: [] });
    if (!Array.isArray(xArr) || !Array.isArray(yArr) || xArr.length !== 4 || yArr.length !== 4) {
        return invalido('Se requieren exactamente cuatro probetas Proctor completas.');
    }
    const datoReal = value => value !== null && value !== undefined &&
        typeof value !== 'boolean' && String(value).trim() !== '' && Number.isFinite(Number(value));
    if (!xArr.every(datoReal) || !yArr.every(datoReal)) {
        return invalido('Faltan contenidos de humedad o densidades secas medidos.');
    }
    const x = xArr.map(Number);
    const y = yArr.map(Number);
    if (x.some(v => v < 0) || y.some(v => v <= 0)) {
        return invalido('Humedades o densidades Proctor fuera de rango físico.');
    }
    if (x.some((v, i) => x.some((other, j) => j > i && Math.abs(v - other) < 1e-5))) {
        return invalido('Humedades repetidas: ajuste cúbico indeterminado.');
    }

    try {
        // Con exactamente cuatro puntos, mínimos cuadrados coincide con la
        // interpolación cúbica (salvo error numérico de la implementación).
        const X_matrix = math.matrix(x.map(w => [1, w, w * w, w * w * w]));
        const Y_matrix = math.matrix(y);
        const Xt = math.transpose(X_matrix);
        let Beta;
        try {
            const XtX_inv = math.inv(math.multiply(Xt, X_matrix));
            Beta = math.multiply(XtX_inv, math.multiply(Xt, Y_matrix));
        } catch (singular) {
            return invalido('No se pudo obtener una cúbica estable con las cuatro mediciones.');
        }

        const coeffs = (Beta.toArray().flat ? Beta.toArray().flat() : Beta.toArray()).map(Number);
        const [a0, a1, a2, a3] = coeffs;
        const evalua = (w) => a0 + a1 * w + a2 * w * w + a3 * w * w * w;

        const rango = Math.max(...x) - Math.min(...x);
        const wMin = Math.min(...x) - 0.05 * rango;
        const wMax = Math.max(...x) + 0.05 * rango;
        const N = 200;

        let mejorW = x[0];
        let mejorY = -Infinity;
        let indiceMaximo = -1;
        for (let i = 0; i <= N; i++) {
            const w = wMin + ((wMax - wMin) * i) / N;
            const d = evalua(w);
            if (Number.isFinite(d) && d > mejorY) {
                mejorY = d;
                mejorW = w;
                indiceMaximo = i;
            }
        }

        // No etiquetar como óptimo un máximo situado en el límite de la
        // grilla: indica que las mediciones no encierran el pico de compactación.
        if (indiceMaximo <= 0 || indiceMaximo >= N || mejorW <= Math.min(...x) ||
            mejorW >= Math.max(...x) || mejorY <= 0) {
            return invalido('La curva no presenta un máximo interior en las humedades medidas.');
        }

        // Curva reducida para graficar (21 puntos de la grilla)
        const puntos = [];
        for (let i = 0; i <= 20; i++) {
            const w = wMin + ((wMax - wMin) * i) / 20;
            puntos.push({ x: Math.round(w * 100) / 100, y: Math.round(evalua(w) * 10000) / 10000 });
        }

        return {
            x: Math.round(mejorW * 10000) / 10000,
            y: Math.round(mejorY * 10000) / 10000,
            a0, a1, a2, a3,
            puntos,
            metodo: 'cubica_mtc',
        };
    } catch (err) {
        return invalido('El ajuste cúbico Proctor no pudo calcularse.');
    }
}

function topologicalSort(formulas) {
    const graph = new Map();
    // Ignorar funciones dinámicas para el ordenamiento topológico
    const allNodes = Object.keys(formulas).filter(key => !key.startsWith('_functions.'));
    const circular = [];

    for (const node of allNodes) {
        graph.set(node, { in: 0, out: [] });
    }

    for (const [node, formula] of Object.entries(formulas)) {
        if (node.startsWith('_functions.')) continue;
        const formulaString = formula.substring(1); // Ignorar el "=" inicial
        const dependencies = getDependencies(formulaString);
        for (const dep of dependencies) {
            const exacto = allNodes.find(n => dep === n);
            if (exacto) {
                graph.get(node).in++;
                graph.get(exacto).out.push(node);
                continue;
            }
            // La dependencia vive dentro de un nodo calculado (p. ej. un campo
            // del objeto que produce regresion_log)
            const padre = allNodes.find(n => dep.startsWith(n + '.'));
            if (padre) {
                graph.get(node).in++;
                graph.get(padre).out.push(node);
                continue;
            }
            // La dependencia es un subarbol de nodos calculados (p. ej.
            // "tables.granulometria" cuando las formulas escriben en
            // "tables.granulometria.malla_XX.pasa"): esperar a todo el
            // subarbol para que el objeto ya traiga los valores calculados.
            const hijos = allNodes.filter(n => n.startsWith(dep + '.'));
            if (hijos.length > 0) {
                graph.get(node).in += hijos.length;
                hijos.forEach(hijo => graph.get(hijo).out.push(node));
            }
        }
    }

    const queue = [];
    for (const node of allNodes) {
        if (graph.get(node).in === 0) {
            queue.push(node);
        }
    }

    const sorted = [];
    while (queue.length > 0) {
        const node = queue.shift();
        sorted.push(node);

        for (const neighbor of graph.get(node).out) {
            graph.get(neighbor).in--;
            if (graph.get(neighbor).in === 0) {
                queue.push(neighbor);
            }
        }
    }

    if (sorted.length < allNodes.length) {
        const sortedSet = new Set(sorted);
        for (const node of allNodes) {
            if (!sortedSet.has(node)) {
                circular.push(node);
            }
        }
    }
    return { sorted, circular };
}

/**
 * Compila y registra en mathjs de forma dinámica cualquier función personalizada
 * configurada en la base de datos bajo claves que empiezan con "_functions."
 */
function registrarFuncionesDinamicas(excelConfig) {
    if (!excelConfig || typeof excelConfig !== 'object') return;

    const mathFuncs = {};
    for (const [key, value] of Object.entries(excelConfig)) {
        if (key.startsWith('_functions.')) {
            const fnName = key.replace('_functions.', '');
            try {
                const compiledFn = new Function(`return (${value})`)();
                mathFuncs[fnName] = compiledFn;
            } catch (err) {
                console.error(`[MOTOR CALC] Error al compilar función dinámica ${fnName}:`, err);
            }
        }
    }

    if (Object.keys(mathFuncs).length > 0) {
        math.import(mathFuncs, { override: true });
    }
}

function runExcelLikeCalculations(excelConfig, formData, tableConfig = null) {
    const { sorted, circular } = topologicalSort(excelConfig);

    if (circular.length > 0) {
        return { error: `Dependencia circular detectada: ${circular.join(', ')}` };
    }

    const dataForLookup = JSON.parse(JSON.stringify(formData));
    if (tableConfig) {
        const simplifiedTableConfig = { tables: {} };
        const tablesRaw = tableConfig.tables || {};
        const tablesArray = Array.isArray(tablesRaw) ? tablesRaw : Object.values(tablesRaw);
        tablesArray.forEach(table => {
            if (table && table.key) {
                const rowsRaw = table.rows || [];
                const rowsArray = Array.isArray(rowsRaw) ? rowsRaw : Object.values(rowsRaw);
                simplifiedTableConfig.tables[table.key] = {
                    rows: rowsArray.map(row => ({
                        key: row?.key,
                        mm: typeof row?.mm === 'number' ? row.mm : Number(row?.mm || 0),
                        tamiz: row?.tamiz,
                        label: row?.label
                    }))
                };
            }
        });
        dataForLookup.tableConfig = simplifiedTableConfig;
    }
    const results = {};

    for (const targetPath of sorted) {
        let formulaString = excelConfig[targetPath].substring(1).trim();
        const dependencies = getDependencies(formulaString);

        dependencies.sort((a, b) => b.length - a.length);

        const scope = {};
        for (const dep of dependencies) {
            const safeDepName = dep.replace(/\./g, '_');
            formulaString = formulaString.split(dep).join(safeDepName);

            let value = getNestedValue(dataForLookup, dep);

            if (typeof value === 'object' && value !== null) {
                // Dejar objeto tal cual
            } else {
                const numericValue = Number(value);
                if (Number.isFinite(numericValue)) {
                    value = numericValue;
                } else {
                    value = 0;
                }
            }

            scope[safeDepName] = value;
        }

        try {
            const result = math.evaluate(formulaString, scope);

            const roundedResult = typeof result === 'number' && isFinite(result)
                ? Math.round(result * 10000) / 10000
                : result;

            setNestedValue(dataForLookup, targetPath, roundedResult);
            setNestedValue(results, targetPath, roundedResult);

        } catch (error) {
            console.error(`[MOTOR CALC EVAL ERROR] en variable: ${targetPath}`, error);
            setNestedValue(results, targetPath, 0);
        }
    }
    return results;
}


// --- MOTOR DE CÁLCULO ANTIGUO (para compatibilidad) ---
function _processSteps(steps, context) {
    if (!steps) return;

    for (const step of steps) {
        if (step.type === 'expression') {
            try {
                const result = math.evaluate(step.expression, context);
                if (step.output) {
                    setNestedValue(context, step.output, result);
                }
            } catch (e) { }
        }
    }
}

/**
 * Determina dinámicamente el Tamaño Máximo Nominal a partir de una lista ordenada de tamices
 * y sus correspondientes valores de porcentaje retenido acumulado.
 * Es completamente genérica y multifuncional: no asume nombres de tamiz ni claves fijas.
 *
 * @param {Array} rows Array de objetos de configuración de filas (ej: tableConfig.tables.granulometria.rows)
 * @param {Object} data Objeto con los datos de resultado o de entrada del ensayo
 * @param {string} acumPath Sufijo o ruta para buscar el retenido acumulado dentro de cada fila (opcional)
 */
function calcularTmnGenerico(rows, data, acumPath = '') {
    const rowsArray = Array.isArray(rows) ? rows : (rows ? Object.values(rows) : []);
    if (rowsArray.length === 0 || typeof data !== 'object' || data === null) {
        return "N/A";
    }

    // Filtrar y ordenar las filas que representen tamices reales con abertura numérica (mm)
    const tamicesValidos = rowsArray
        .filter(row => row && row.key && typeof row.mm === 'number' && Number.isFinite(row.mm))
        .sort((a, b) => b.mm - a.mm); // Asegurar orden descendente de abertura (mayor a menor)

    for (const row of tamicesValidos) {
        let valorAcumulado = 0;

        // Buscar el valor acumulado de este tamiz en el objeto de datos
        if (acumPath) {
            const val = getNestedValue(data, `${row.key}.${acumPath}`, null);
            if (val !== null) {
                valorAcumulado = Number(val);
            }
        } else {
            // Intenta buscar el valor directamente por la clave de la fila, o en propiedades comunes de acumulación
            const rowData = data[row.key];
            if (rowData !== undefined) {
                if (typeof rowData === 'object' && rowData !== null) {
                    valorAcumulado = Number(rowData.acum_retenido_porcentaje ?? rowData.acum ?? rowData.porcRetAcumulado ?? rowData.porc_acum ?? 0);
                } else {
                    valorAcumulado = Number(rowData);
                }
            } else if (data.acum && data.acum[row.key] !== undefined) {
                valorAcumulado = Number(data.acum[row.key]);
            } else if (data.porcRetAcumulado && data.porcRetAcumulado[row.key] !== undefined) {
                valorAcumulado = Number(data.porcRetAcumulado[row.key]);
            } else if (data.porcRetenidoAcumulado && data.porcRetenidoAcumulado[row.key] !== undefined) {
                valorAcumulado = Number(data.porcRetenidoAcumulado[row.key]);
            }
        }

        // Si el acumulado es mayor a 0 (tolerancia para ruidos de punto flotante)
        if (Number.isFinite(valorAcumulado) && valorAcumulado > 0.01) {
            return row.tamiz || row.label || `${row.mm} mm`;
        }
    }

    return "N/A";
}


/**
 * Calcula el diámetro correspondiente a un determinado porcentaje que pasa (ej: D10, D30, D50, D60)
 * por interpolación semilogarítmica exacta entre los tamices del ensayo.
 */
function calcularDxGenerico(rows, data, porcentaje, valueKey = 'pasa') {
    const rowsArray = Array.isArray(rows) ? rows : (rows ? Object.values(rows) : []);
    if (rowsArray.length === 0 || typeof data !== 'object' || data === null) {
        return 0;
    }

    const puntos = [];
    for (const row of rowsArray) {
        if (!row || !row.key || typeof row.mm !== 'number' || !Number.isFinite(row.mm)) {
            continue;
        }
        const pasaVal = getNestedValue(data, `${row.key}.${valueKey}`, null);
        if (pasaVal !== null) {
            const pasaNum = Number(pasaVal);
            if (Number.isFinite(pasaNum)) {
                puntos.push({ mm: row.mm, pasa: pasaNum });
            }
        }
    }

    if (puntos.length === 0) return 0;

    // Ordenar de menor a mayor abertura para facilitar la interpolación semilogarítmica
    puntos.sort((a, b) => a.mm - b.mm);

    // Si coincide exactamente con alguno
    for (const pt of puntos) {
        if (Math.abs(pt.pasa - porcentaje) < 1e-5) {
            return pt.mm;
        }
    }

    // Buscar los dos puntos que encierran el porcentaje
    for (let i = 0; i < puntos.length - 1; i++) {
        const p1 = puntos[i];     // Menor abertura
        const p2 = puntos[i + 1]; // Mayor abertura

        const minPasa = Math.min(p1.pasa, p2.pasa);
        const maxPasa = Math.max(p1.pasa, p2.pasa);

        if (porcentaje >= minPasa && porcentaje <= maxPasa) {
            if (Math.abs(maxPasa - minPasa) < 1e-5) {
                return p1.mm;
            }
            // Interpolación semilogarítmica
            const logD1 = Math.log10(p1.mm);
            const logD2 = Math.log10(p2.mm);
            const logDx = logD1 + ((porcentaje - p1.pasa) / (p2.pasa - p1.pasa)) * (logD2 - logD1);
            return Math.round(Math.pow(10, logDx) * 10000) / 10000;
        }
    }

    // Si el porcentaje es menor que el menor pasa registrado, el diámetro
    // no existe para este suelo (p. ej. D10 con pasa mínimo 10.04%): null
    // para que la UI muestre "—" y Cu/Cc queden en 0 en vez de NaN.
    if (porcentaje < puntos[0].pasa) {
        return null;
    }

    // Si el porcentaje es mayor que el mayor pasa registrado
    if (porcentaje > puntos[puntos.length - 1].pasa) {
        return puntos[puntos.length - 1].mm;
    }

    return 0;
}

// --- CLASIFICACION DE SUELOS (puerto del VBA de los formatos MTC) ---

/**
 * Clasificacion SUCS (ASTM D2487) a partir de la granulometria y los
 * limites: finos = % pasa N°200, grava = 100 - % pasa N°4,
 * arena = % pasa N°4 - % pasa N°200, Cu/Cc y carta de plasticidad
 * (linea A = 0.73*(LL-20)). Devuelve el simbolo de grupo (GW, GP-GM,
 * SC, CL, CH, ...) o '' cuando faltan datos.
 */
function clasificarSucs(gravaInput, arenaInput, finosInput, cuInput, ccInput, llInput, ipInput) {
    const num = (v) => {
        const n = Number(v);
        return Number.isFinite(n) ? n : null;
    };
    const finos = num(finosInput);
    const grava = num(gravaInput);
    const arena = num(arenaInput);
    const cu = num(cuInput) || 0;
    const cc = num(ccInput) || 0;
    const ll = num(llInput);
    const ip = num(ipInput);

    if (finos === null || grava === null || arena === null) return '';
    if (grava <= 0 && arena <= 0) return '';

    const lineaA = 0.73 * ((ll || 0) - 20);

    // ---- Suelos finos (>= 50% pasa N°200) ----
    if (finos >= 50) {
        if (ll === null || ll <= 0) return '';
        if (ip === null) return '';
        if (ll < 50) return ip >= lineaA ? 'CL' : 'ML';
        return ip >= lineaA ? 'CH' : 'MH';
    }

    const esGrava = grava > arena;
    const bienGradada = esGrava
        ? (cu >= 4 && cc >= 1 && cc <= 3)
        : (cu >= 6 && cc >= 1 && cc <= 3);
    const prefijo = esGrava ? 'G' : 'S';
    const ipArcillosa = ip !== null && ip >= 7 && ip >= lineaA;

    if (finos < 5) {
        return bienGradada ? `${prefijo}W` : `${prefijo}P`;
    }
    if (finos <= 12) {
        if (bienGradada) return ipArcillosa ? `${prefijo}W-${prefijo}C` : `${prefijo}W-${prefijo}M`;
        return ipArcillosa ? `${prefijo}P-${prefijo}C` : `${prefijo}P-${prefijo}M`;
    }
    return ipArcillosa ? `${prefijo}C` : `${prefijo}M`;
}

/**
 * Clasificacion AASHTO M-145 con indice de grupo:
 * GI = (F-35)*(0.2+0.005*(LL-40)) + 0.01*(F-15)*(IP-10), terminos
 * negativos a cero y redondeado. Devuelve "A-2-6 (3)" o '' si faltan
 * datos.
 */
function clasificarAashto(p10Input, p40Input, p200Input, llInput, ipInput) {
    const num = (v) => {
        const n = Number(v);
        return Number.isFinite(n) ? n : null;
    };
    const p10 = num(p10Input);
    const p40 = num(p40Input);
    const p200 = num(p200Input);
    const ll = num(llInput) || 0;
    const ip = num(ipInput) || 0;

    if (p40 === null || p200 === null) return '';

    let grupo = '';
    if (p200 <= 35) {
        if (p10 !== null && p10 <= 50 && p40 <= 30 && p200 <= 15 && ip <= 6) {
            grupo = 'A-1-a';
        } else if (p10 !== null && p10 > 50 && p40 <= 50 && p200 <= 25 && ip <= 6) {
            grupo = 'A-1-b';
        } else if (p40 > 50 && p200 <= 10 && ip <= 6) {
            grupo = 'A-3';
        } else if (ll <= 40) {
            grupo = ip <= 10 ? 'A-2-4' : 'A-2-6';
        } else {
            grupo = ip <= 10 ? 'A-2-5' : 'A-2-7';
        }
    } else {
        if (ll <= 0) return '';
        if (ll <= 40) {
            grupo = ip <= 10 ? 'A-4' : 'A-6';
        } else {
            grupo = ip <= 10 ? 'A-5' : (ip <= ll - 30 ? 'A-7-5' : 'A-7-6');
        }
    }

    let t1 = (p200 - 35) * (0.2 + 0.005 * (ll - 40));
    let t2 = 0.01 * (p200 - 15) * (ip - 10);
    if (t1 < 0) t1 = 0;
    if (t2 < 0) t2 = 0;
    const gi = Math.round(t1 + t2);
    return `${grupo} (${gi})`;
}

// --- FUNCIÓN EXPORTADA PRINCIPAL (ADAPTADOR) ---
export function calcularResultados(calculationConfig, inputData, tableConfig = null) {
    if (tableConfig?.procedimiento_cbr_variantes === true && esVarianteCBR(inputData)) {
        return { results: { cbr_variante: calcularCBRVariante(inputData) } };
    }
    if (!calculationConfig || Object.keys(calculationConfig).length === 0) {
        return {};
    }

    // Registrar en caliente las funciones dinámicas inyectadas por la DB
    registrarFuncionesDinamicas(calculationConfig);

    // Detección: Si la config tiene "steps", usamos el motor antiguo
    if (calculationConfig.steps) {
        const context = { inputs: { formData: inputData }, vars: {}, results: {}, ...math };

        // Inicializar variables
        if (calculationConfig.vars) {
            for (const varName in calculationConfig.vars) {
                context.vars[varName] = calculationConfig.vars[varName];
            }
        }

        _processSteps(calculationConfig.steps, context);
        return context.results;
    }

    // Detección: Si la config es un objeto de fórmulas (Estilo Excel), usamos el motor nuevo
    const resultados = runExcelLikeCalculations(calculationConfig, inputData, tableConfig);
    if (tableConfig?.procedimiento_proctor_abc === true) {
        const dato = (key) => inputData?.[`general_fields.${key}`] ?? inputData?.general_fields?.[key];
        const procedimiento = evaluarProctorABC(dato('retenido_n4'), dato('retenido_3_8'), dato('retenido_3_4'), dato('metodo_especificado'));
        setNestedValue(resultados, 'results.proctor_abc', procedimiento);
        setNestedValue(resultados, 'results.metodo_abc', procedimiento.metodo);
    }
    return resultados;
}

// Re-importar funciones para el motor antiguo si es necesario para mathjs
math.import({
    get: getNestedValue,
    set: setNestedValue,
    isFinite: Number.isFinite,
    isObject: (val) => typeof val === 'object' && val !== null,
    values: Object.values,
    safeDivide,
    firstPositive,
    regresion_cuadratica: calcularMaximoCuadratico,
    regresion_log: calcularRegresionLinealLog,
    proctor_mtc: proctorMtc,
    obtener_tmn: calcularTmnGenerico,
    calcular_dx: calcularDxGenerico,
    clasificar_sucs: clasificarSucs,
    clasificar_aashto: clasificarAashto
}, {
    override: true
});
