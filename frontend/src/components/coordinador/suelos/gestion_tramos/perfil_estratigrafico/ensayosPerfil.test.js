import { resumirResultadosEnsayo, resetCacheEnsayos } from './ensayosPerfil';
import { calcularResultados } from '../../ensayos/ensayos.calculos';

jest.mock('../../ensayos/ensayos.calculos', () => ({ calcularResultados: jest.fn() }));

beforeEach(() => { resetCacheEnsayos(); jest.clearAllMocks(); });

test('muestra resultados persistidos con prefijo results, cero y precisión configurada', () => {
    expect(resumirResultadosEnsayo({
        id: 1,
        nombre_ensayo: 'Nuevo ensayo importado',
        resultado: { limites: { ll: 30.24, ip: 0 } },
        results_config: { data_source_key: 'results.limites', groups: [{ fields: [
            { name: 'll', label: 'LL (%)', digits: 1 },
            { name: 'ip', label: 'IP (%)', digits: 0 }
        ] }] }
    })).toBe('LL (%): 30.2 · IP (%): 0');
});

test('calcula los resultados de ensayos importados con el motor del perfil', () => {
    calcularResultados.mockReturnValue({ results: { proctor: { mds: 2.123 } } });
    expect(resumirResultadosEnsayo({
        id: 2, datos_formulario: { tables: {} }, config_calculos: {},
        results_config: { groups: [{ data_source_key: 'results.proctor', fields: [
            { name: 'mds', label: 'MDS', digits: 3 }
        ] }] }
    })).toBe('MDS: 2.123');
    expect(calcularResultados).toHaveBeenCalledTimes(1);
});

test('expresa la ausencia de resultados sin mostrar el nombre importado', () => {
    expect(resumirResultadosEnsayo({ id: 3, nombre_ensayo: 'Nuevo ensayo importado' }))
        .toBe('Sin resultados disponibles');
});
