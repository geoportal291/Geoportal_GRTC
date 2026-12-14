import { CesiumEngine } from './CesiumEngine';

jest.mock('../cesiumLoader', () => ({ loadCesium: jest.fn() }));

describe('presupuesto y ciclo de vida del visor 3D', () => {
    let engine;
    let viewer;
    let hidden;

    beforeEach(() => {
        hidden = false;
        Object.defineProperty(document, 'hidden', { configurable: true, get: () => hidden });
        Object.defineProperty(navigator, 'hardwareConcurrency', { configurable: true, value: 4 });
        Object.defineProperty(navigator, 'deviceMemory', { configurable: true, value: 4 });
        viewer = {
            isDestroyed: jest.fn(() => false),
            destroy: jest.fn(),
            resize: jest.fn(),
            scene: { globe: {}, postProcessStages: { fxaa: {} }, requestRender: jest.fn() }
        };
        engine = new CesiumEngine();
        engine.viewer = viewer;
    });

    afterEach(() => engine.destroy());

    it('acota el framebuffer 4K y mantiene resolución nativa en ventanas pequeñas', () => {
        const container = { clientWidth: 3840, clientHeight: 2160 };
        engine.configurePerformance(container);
        expect(container.clientWidth * container.clientHeight * viewer.resolutionScale ** 2).toBeCloseTo(900000);
        container.clientWidth = 800;
        container.clientHeight = 600;
        window.dispatchEvent(new Event('resize'));
        expect(viewer.resolutionScale).toBe(1);
    });

    it('suspende pestañas ocultas, reanuda el visor y libera los listeners al salir', () => {
        engine.configurePerformance({ clientWidth: 1600, clientHeight: 900 });
        hidden = true;
        document.dispatchEvent(new Event('visibilitychange'));
        expect(viewer.useDefaultRenderLoop).toBe(false);
        hidden = false;
        document.dispatchEvent(new Event('visibilitychange'));
        expect(viewer.useDefaultRenderLoop).toBe(true);
        expect(viewer.resize).toHaveBeenCalledTimes(2);
        engine.destroy();
        viewer.scene.requestRender.mockClear();
        window.dispatchEvent(new Event('resize'));
        document.dispatchEvent(new Event('visibilitychange'));
        expect(viewer.scene.requestRender).not.toHaveBeenCalled();
    });
});
