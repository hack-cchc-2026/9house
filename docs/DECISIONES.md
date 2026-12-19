# Decisiones técnicas

Una línea de contexto, la decisión y por qué. Lo más nuevo arriba.

| Fecha y hora | Decisión | Por qué |
| --- | --- | --- |
| Sáb 19, 03:10 | `vano_distinto` compara contra la convención del proyecto (mediana de las diferencias arquitectura↔estructura, 21 cm en BIM4LCA), no contra cero | 254 de 290 diferencias eran exactamente la convención de marcos: el hallazgo es salirse de la norma del propio proyecto. Aberturas corridas (varias ventanas) y diferencias >50 cm se descartan como convención |
| Sáb 19, 03:10 | `muro_sobre_pilar` exige 5 cm de penetración mínima | Un tabique que roza o remata contra el pilar es construcción normal; con 5 cm quedan 84 casos revisables y el descarte con motivo alimenta la regla de fase 8 |
| Sáb 19, 03:10 | `cielo_bajo_altura` mide altura libre geométrica (cota inferior del cielo menos elevación del piso) contra 2,35 m | En el modelo real da 0 (cielos entre 2,50 y 3,00 m): la regla queda probada y se encenderá con el error plantado |
| Sáb 19, 02:30 | La web llama a su propia ruta `/api/*` (route handler de Next), que reenvía a la API agregando `X-Api-Key` desde el servidor, con lista blanca de rutas | La llave nunca llega al navegador (con `NEXT_PUBLIC_` cualquiera la ve con F12) y la API puede cerrarse a llamadas directas. No reemplaza un login: la web sigue abierta a quien tenga la URL, suficiente para la demo |
| Sáb 19, 02:10 | `.glb` por especialidad con trimesh (nodo = GlobalId), servidos estáticos desde `web/public/modelos/` | El wheel de pip no trae IfcConvert ni serializador glTF; 47 MB totales caben en el repo y en Vercel, sin bucket ni URLs firmadas en la ruta crítica. El visor resalta buscando el nodo por GlobalId |
| Sáb 19, 02:00 | Llave compartida opcional (`API_KEY` + header `X-Api-Key`) en aprobar/descartar y `/eventos` | La API desplegada es pública: sin esto cualquiera aprueba hallazgos. Sin la variable queda abierta (desarrollo y pruebas); JWT por rol cuando haya más de un coordinador |
| Sáb 19, 01:40 | `RepoMemoria` y `make sembrar` cargan `data/hallazgos.json` (motor) si existe, si no los ejemplos | La detección real llega igual a la web con o sin Supabase; una sola fuente para memoria y siembra |
| Sáb 19, 01:00 | Fase 1 detecta solo cruces estructura×clima (`viga_ducto`, `losa_sin_pasada`, `holgura_mantencion`) | Son los únicos donde intersección = incompatibilidad; un muro que envuelve a su pilar o un cielo junto a un ducto son legítimos y llenarían la bandeja de falsos positivos. Los otros tres tipos son reglas con criterio (fase 2) |
| Sáb 19, 01:00 | Cañerías (26.000 `IfcPipe*` del IFC de HVAC) fuera de la detección | Son red sanitaria/calefacción, no clima; triplican el tiempo de geometría sin aportar a los seis tipos |
| Sáb 19, 01:00 | `ifcopenshell.geom.tree` directo (backend `opencascade.trianglebvh`), no el CLI de ifcclash | Es el mismo motor que usa ifcclash por dentro, con acceso a penetración, puntos y pares sin parsear su JSON |
| Sáb 19, 01:00 | Detección offline (`scripts/detectar.py` → `data/hallazgos.json`); la API solo sirve resultados | El IFC de clima pesa 329 MB; la demo precalcula (CLAUDE.md §8) y el backend desplegado no necesita IfcOpenShell en fase 1 |
| Sáb 19, 01:00 | El piso de un hallazgo se deduce por cota Z contra los pisos de arquitectura | El IFC de estructura declara un solo piso "Unknown": la contención espacial no sirve ahí |
| Sáb 19, 01:00 | API y web en Vercel (dos proyectos: `compatibiliza-api` en la raíz, `compatibiliza-web` en `web/`) en lugar de Railway | La prueba de Railway venció; Vercel corre FastAPI como función (IfcOpenShell cabe en el límite de 500 MB) y ya teníamos la cuenta. El Dockerfile queda para mover la API a un contenedor si la verificación de alternativas pasa los 60 s |
| Sáb 19, 01:00 | Supabase en la cuenta de Wingsoft (plan Pro), región us-east-2, mismo lado que Vercel (iad1) | Lo creó Danilo; la API y la base quedan cerca y la latencia entre ambas es baja |
| Sáb 19, 01:00 | Un solo `requirements.txt` en la raíz | Vercel lo lee desde la raíz y no acepta `-r`; Docker y `make instalar` usan el mismo archivo |
| Sáb 19, 01:00 | Set de datos: edificio de oficinas en hormigón, permiso de edificación (ARK Revit + STRUC + HVAC) | Es el único trío con niveles coherentes entre especialidades (Level_03 = 63,65 m en arquitectura y clima) |
| Sáb 19, 00:40 | Supabase (Postgres) con RLS activo y sin políticas; solo el backend accede con la service key | La web nunca toca la base: todo pasa por la API, que valida y registra. Cero riesgo de exponer datos con la llave pública |
| Sáb 19, 00:40 | Hallazgos y cambios guardan el objeto completo del contrato en `datos` (jsonb) y repiten como columnas solo lo que se filtra | El contrato puede crecer sin migraciones; las columnas permiten filtrar por estado o severidad con índices |
| Sáb 19, 00:40 | Llave primaria (proyecto_id, id) en hallazgos y cambios | Los ids legibles (H-001, C-003) se repiten entre proyectos; así escala a muchos proyectos sin cambiar el contrato |
| Sáb 19, 00:40 | Tabla `eventos` como bitácora única (actor, hallazgo, cambio, adjunto) | Es el respaldo de "ningún cambio se pierde" y la base de la bitácora de la fase 8 |
| Sáb 19, 00:40 | Patrón repositorio en `backend/db.py`: Supabase si hay llaves, memoria con los ejemplos si no | Nadie queda bloqueado esperando la base; las pruebas corren sin red |
| Sáb 19, 00:40 | Buckets privados `modelos` y `capturas`; el backend entrega URLs firmadas | Los modelos y capturas no quedan públicos por accidente |
| Vie 18, 20:00 | Contrato JSON con esquemas (`contrato/`) antes de programar | Cuatro personas en paralelo, tres remotas: cada pieza avanza con ejemplos falsos sin esperar a las otras |
| Vie 18, 20:00 | IFC + IfcOpenShell/IfcClash para la geometría | Formato abierto del Estándar BIM para Proyectos Públicos; geometría exacta y repetible en código, no en la IA |
| Vie 18, 20:00 | Datos BIM4LCA (edificio de oficinas) | Modelos públicos reales con arquitectura, estructura y clima separados, licencia CC BY-SA 4.0 |
| Sáb 19 04:30 | Fase 5: POST /cambios aplica el cambio en una copia del IFC en /tmp y re-detecta solo los ductos dentro de la caja del elemento ampliada 5 m | El cambio en vivo tarda ~8 s en vez de los ~2 min de la detección completa; los IFC de data/ nunca se tocan |
| Sáb 19 04:30 | altura_m escala el perfil de la viga manteniendo el borde superior fijo, clonando antes la representación (copy_deep) | Las vigas de un tipo comparten perfil: sin clonar, cambiar una cambiaba sus ~50 hermanas; el tope fijo refleja que la viga cuelga de la losa |
| Sáb 19 04:30 | El despliegue sin IFC (Vercel) responde 503 en POST /cambios | La geometría corre donde están los modelos (local/contenedor); el resto de la API sigue sirviendo |
