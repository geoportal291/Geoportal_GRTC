/** ACL de lectura de ensayos: usa las mismas asignaciones que /api/user-projects. */
async function obtenerProyectosPermitidos(usuario, buscarProyectosAsignados) {
    if (!usuario?.id) return new Set();
    if (usuario.rol_nombre === 'ADMIN') return null;

    const proyectos = await buscarProyectosAsignados(usuario.id);
    return new Set(proyectos
        .map((proyecto) => proyecto.proyecto_id)
        .filter((id) => id !== null && id !== undefined)
        .map(String));
}

function puedeVerEnsayo(ensayo, proyectosPermitidos) {
    if (!ensayo) return false;
    if (proyectosPermitidos === null) return true; // ADMIN

    const idProyecto = ensayo.proyecto_id;
    return idProyecto !== null && idProyecto !== undefined
        && proyectosPermitidos instanceof Set
        && proyectosPermitidos.has(String(idProyecto));
}

function crearMiddlewareLecturaEnsayo({ obtenerDetalleEnsayo, buscarProyectosAsignados }) {
    return async (req, res, next) => {
        try {
            const proyectosPermitidos = await obtenerProyectosPermitidos(req.user, buscarProyectosAsignados);
            const ensayo = await obtenerDetalleEnsayo(req.params.id, { skipBackfill: true });

            if (!ensayo) return res.status(404).json({ error: 'Ensayo no encontrado' });
            if (!puedeVerEnsayo(ensayo, proyectosPermitidos)) {
                return res.status(403).json({ error: 'No tienes acceso al proyecto de este ensayo' });
            }

            req.ensayoAutorizado = ensayo;
            next();
        } catch (error) {
            console.error('Error al autorizar la lectura del ensayo:', error);
            res.status(500).json({ error: 'Error al validar acceso al ensayo' });
        }
    };
}

async function filtrarEnsayosPermitidos(ensayos, proyectosPermitidos, obtenerDetalleEnsayo) {
    if (proyectosPermitidos === null) return ensayos;

    const visibles = [];
    for (const ensayo of ensayos) {
        // Resolver el proyecto desde el estrato evita confiar en un proyecto_id obsoleto.
        const detalle = await obtenerDetalleEnsayo(ensayo.id, {
            skipBackfill: true,
            omitProctorGranulometria: true
        });
        if (puedeVerEnsayo(detalle, proyectosPermitidos)) visibles.push(ensayo);
    }
    return visibles;
}

module.exports = {
    obtenerProyectosPermitidos,
    puedeVerEnsayo,
    crearMiddlewareLecturaEnsayo,
    filtrarEnsayosPermitidos
};
