# Decisiones técnicas

Una línea de contexto, la decisión y por qué. Lo más nuevo arriba.

| Fecha y hora | Decisión | Por qué |
| --- | --- | --- |
| Sáb 19, 01:00 | Fase 1 detecta solo cruces estructura×clima (`viga_ducto`, `losa_sin_pasada`, `holgura_mantencion`) | Son los únicos donde intersección = incompatibilidad; un muro que envuelve a su pilar o un cielo junto a un ducto son legítimos y llenarían la bandeja de falsos positivos. Los otros tres tipos son reglas con criterio (fase 2) |
| Sáb 19, 01:00 | Cañerías (26.000 `IfcPipe*` del IFC de HVAC) fuera de la detección | Son red sanitaria/calefacción, no clima; triplican el tiempo de geometría sin aportar a los seis tipos |
| Sáb 19, 01:00 | `ifcopenshell.geom.tree` directo (backend `opencascade.trianglebvh`), no el CLI de ifcclash | Es el mismo motor que usa ifcclash por dentro, con acceso a penetración, puntos y pares sin parsear su JSON |
| Sáb 19, 01:00 | Detección offline (`scripts/detectar.py` → `data/hallazgos.json`); la API solo sirve resultados | El IFC de clima pesa 329 MB; la demo precalcula (CLAUDE.md §8) y el backend desplegado no necesita IfcOpenShell en fase 1 |
| Sáb 19, 01:00 | JSON en disco en vez de Supabase para los estados de fase 1 | Un servicio menos en la ruta crítica a las 03:00; la interfaz de la API no cambia al migrar a Postgres cuando haya concurrencia real |
| Sáb 19, 01:00 | El piso de un hallazgo se deduce por cota Z contra los pisos de arquitectura | El IFC de estructura declara un solo piso "Unknown": la contención espacial no sirve ahí |
| Vie 18, 20:00 | Contrato JSON con esquemas (`contrato/`) antes de programar | Cuatro personas en paralelo, tres remotas: cada pieza avanza con ejemplos falsos sin esperar a las otras |
| Vie 18, 20:00 | IFC + IfcOpenShell/IfcClash para la geometría | Formato abierto del Estándar BIM para Proyectos Públicos; geometría exacta y repetible en código, no en la IA |
| Vie 18, 20:00 | Datos BIM4LCA (edificio de oficinas) | Modelos públicos reales con arquitectura, estructura y clima separados, licencia CC BY-SA 4.0 |
