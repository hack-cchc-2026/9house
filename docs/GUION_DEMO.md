# Guion de la demo y pitch (5 minutos)

Presenta: Sebastián. Pantalla: https://compatibiliza-web.vercel.app (portada, después /app).
Teléfono de apoyo: registrado como calculista ("Soy calculista") antes de subir.

## Antes de subir (10 minutos antes)

1. Abrir en pestañas: portada `/`, `/app`, `/app/bitacora` y `/app/jueces`.
2. `GET https://compatibiliza-web.vercel.app/api/health` responde `datos: supabase` y `whatsapp: meta`.
   La web ya apunta al motor en Railway (verificado el sábado en la noche); si ese health falla, revisar `API_URL` en Vercel.
3. Teléfono del calculista registrado. Clima registrado en un segundo teléfono (o en el modo de respaldo).
4. Audio grabado en el teléfono, listo para enviar: "La viga del eje 3 entre D y E del tercer piso la bajamos a 65 centímetros de alto".
   **Ojo con el valor:** si un ensayo ya dejó la viga en ese alto, el agente responde que ya está así y no registra nada. Antes de subir, mirar el último valor en la bitácora y grabar el audio con uno distinto (60, 65 o 75).
5. Disparar el resumen del día para que se vea en `/app/jueces`: `curl -X POST $API/whatsapp/resumen -H "X-Api-Key: $LLAVE"`.
6. Si WhatsApp no responde en la prueba: la demo se hace entera desde `/app/jueces`, "Mensajes en vivo", escribiendo como Estructura.
7. No correr `make sembrar` sin avisar a Paul: reinicia los estados.

## Minuto a minuto

| Tiempo | Qué se dice | Qué se muestra |
| --- | --- | --- |
| 0:00–0:30 | "Cuando un especialista cambia algo, rompe el trabajo de otro y nadie se entera hasta que aparece en la obra. Y sin registro, ese trabajo adicional no se cobra." | Portada: "Ningún cambio se pierde" y la cifra de choques |
| 0:30–1:00 | "Tomamos los modelos reales de un edificio de oficinas (BIM4LCA): arquitectura, estructura y clima. Nuestro motor encontró más de mil choques y problemas de compatibilidad en seis categorías." | `/app`: contadores Urgentes, Por revisar, Resueltos |
| 1:00–2:15 | "El calculista cambia una viga en obra y lo dice como lo diría por WhatsApp: un audio." Enviar el audio en vivo. "Compatibiliza lo transcribe, ubica la viga en el modelo, aplica el cambio en una copia y vuelve a detectar." | Teléfono proyectado o `/app/jueces`: el audio, la respuesta con C-00X y los conflictos nuevos |
| 2:15–2:45 | "Solo se avisa a quien le afecta: clima. Estructura y arquitectura no reciben ruido. Clima responde 'recibido' y queda el acuse." | `/app/jueces`: aviso con borde naranja a Clima, el "recibido" y el acuse |
| 2:45–3:45 | "El coordinador abre el choque. El agente propone alternativas de un catálogo cerrado; el motor verifica cada una en una copia del modelo, cuenta choques nuevos y calcula el costo en pesos. Lo que toca estructura queda marcado para el calculista." Tocar Verificar y aprobar. | `/app`: tarjeta del hallazgo con alternativas, choques nuevos, costo y botón Aprobar |
| 3:45–4:20 | "Todo queda en la bitácora: quién pidió el cambio, por qué canal, a quién se avisó, quién confirmó y qué aprobó el coordinador. Es el respaldo para cobrar un adicional. Y el jefe recibe el resumen del día por WhatsApp sin pedirlo." | `/app/bitacora`; el resumen del día en `/app/jueces` |
| 4:20–5:00 | Las cinco preguntas (abajo) y cierre: "La IA lee, propone y redacta. El código calcula y verifica. La persona aprueba." | Portada, sección "Por qué confiar" |

## Las cinco preguntas del jurado

| Pregunta | Respuesta corta |
| --- | --- |
| ¿Quién es su dueño? | El coordinador de proyecto o BIM. |
| ¿Cómo actúa? | Al subir un proyecto y con cada cambio que llega por WhatsApp (audio, texto o foto) o una revisión nueva. |
| ¿Hasta dónde llega sola? | Detecta, propone, verifica y redacta. No envía ni aprueba sin el coordinador. Lo que toca estructura va al calculista. |
| ¿Cómo se corrige? | Cada descarte con motivo se vuelve regla para el agente; cada hallazgo muestra su evidencia (elementos, piso, penetración). |
| ¿Qué necesita en una empresa real? | Modelos o planos por especialidad, la lista de especialistas con su WhatsApp y una tabla de precios unitarios. |

## Preguntas probables y respuestas

- **¿Por qué esta arquitectura?** El motor es determinista (IfcOpenShell): la geometría y los choques los calcula código, no la IA. La IA solo interpreta el mensaje, propone del catálogo y redacta. Detalle en `docs/DECISIONES.md`.
- **¿Cómo escala?** La detección inicial se precalcula una vez por revisión; cada cambio re-detecta solo los elementos cercanos (caja envolvente), por eso responde en segundos. El motor corre en un servidor con los modelos en memoria (Railway); la web y la API de lectura, en Vercel; los datos, en Supabase.
- **¿Y si la IA se equivoca?** Ningún cambio de geometría se acepta sin que el motor lo verifique, y nada sale a un especialista sin aprobación del coordinador. Si el agente no entiende el mensaje, pregunta: en la prueba real del sábado un audio llegó transcrito sin el piso, el agente encontró una viga con ese nombre en cada piso y pidió aclarar cuál antes de tocar nada (quedó como C-005 en la bitácora, por si piden verlo).
- **¿Por qué WhatsApp?** Es donde ya ocurren los cambios en obra. No hay que instalar nada: se escanea un QR y se manda un mensaje.
- **¿Qué pasa con los datos personales?** Los teléfonos se usan solo en la demo; en pantalla se ven los últimos 4 dígitos y `DELETE /especialistas` los borra al terminar.

## Plan B

| Falla | Qué hacer |
| --- | --- |
| WhatsApp no entrega | `/app/jueces`, "Mensajes en vivo": escribir como Estructura el mismo texto del audio. Es el mismo camino del webhook. |
| El motor tarda o no responde | Mostrar un cambio ya registrado en `/app/bitacora` y sus hallazgos en `/app`. |
| Internet del lugar cae | Clips de 30 segundos de cada fase grabados de antemano. |

## Después de la demo

1. `DELETE /especialistas` (borra teléfonos y mensajes de los jueces).
2. Revocar todas las llaves compartidas por chat durante el evento (Anthropic, Groq, Meta —token y verify token del webhook—, Supabase service key).
