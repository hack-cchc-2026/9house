# Decisiones técnicas

Una línea de contexto, la decisión y por qué. Lo más nuevo arriba.

| Fecha y hora | Decisión | Por qué |
| --- | --- | --- |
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
