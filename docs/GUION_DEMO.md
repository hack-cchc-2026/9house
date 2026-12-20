# Demo en vivo, paso a paso

Es una demo, no un pitch: se muestra el producto funcionando con un cambio real que entra por WhatsApp.
Web: https://compatibiliza-web.vercel.app/app

## Qué es "clima" (para hablar todos de lo mismo)

Clima = climatización del edificio: aire acondicionado, calefacción y ventilación (HVAC en inglés; por eso el modelo se llama HVAC.zip). En Compatibiliza aparece de tres formas:

1. **Especialidad**: una de las tres que comparamos (arquitectura, estructura, clima), cada una con su modelo IFC.
2. **Elementos**: los ductos. El choque típico es viga (estructura) contra ducto (clima): 711 de los 1.127 hallazgos iniciales.
3. **Persona**: el proyectista de clima, que recibe el aviso por WhatsApp.

Por qué sale tanto: la estructura casi nunca se mueve, así que el que se adapta es el ducto. Por eso las alternativas son "subir ducto" o "desviar ducto" (trabajo de clima), y si hay que tocar la viga, va al calculista. En la demo: el calculista baja una viga por audio → el motor detecta que choca con ductos → el aviso llega solo a clima, no a todos.

## Quién hace qué

| Persona | Qué tiene | Qué hace |
| --- | --- | --- |
| Presentador: **Gus** | Computador proyectado con `/app` abierto | Narra y opera la web |
| Calculista: **Danilo** (por confirmar; ya probó el audio el sábado) | Teléfono 1, registrado con "Soy calculista" | Manda el audio del cambio; puede hacerlo a distancia |
| Clima: **Seba** | Teléfono 2, registrado con "Soy clima" | Recibe el aviso, lo muestra al jurado y responde "recibido" |

Si no hay dos teléfonos, Clima se hace desde `/app/jueces` ("Mensajes en vivo", escribir como Clima).

### Si presenta Seba solo (plan B, sin Gus)

- Seba narra, opera el computador y hace de Clima con su propio teléfono (lo deja boca arriba al lado del computador).
- Danilo sigue de calculista a distancia, en una llamada con el audio de la sala. La señal para enviar es la frase de Seba "Ahora el calculista manda un cambio por WhatsApp".
- Si la llamada se corta: Seba escribe el cambio como Estructura en `/app/jueces` ("Mensajes en vivo") y sigue igual.
- Tiempos para 5 minutos: pasos 1 y 2 en 45 s, pasos 3 a 6 en 2 min (incluye la espera del audio), paso 7 en 30 s, pasos 8 a 10 en 1 min 30 s, cierre en 15 s. Si el audio tarda, llenar la espera con "El motor está aplicando el cambio en una copia del modelo y volviendo a buscar choques solo alrededor de esa viga".

## Preparación (15 minutos antes)

1. `https://motor-production-c4dcf2de.up.railway.app/health` responde `datos: supabase` y `whatsapp: meta`.
2. La web apunta a ese motor (`API_URL` de compatibiliza-web en Vercel, configurado el sábado 19). Si alguien lo cambia, "Verificar" y los cambios escritos desde Jueces responden 503.
3. Los dos teléfonos registrados: en `/app/jueces`, Calculista y Clima muestran "1 registrado" o más.
4. En el teléfono 1, el audio ya grabado, sin enviar: "La viga del eje 3 entre D y E del tercer piso la subimos a 70 centímetros de alto".
   **Ojo con el valor:** si un ensayo (o el sábado: C-003 la dejó en 0,70) ya puso la viga en ese alto, el agente responde que ya está así y no registra nada. Mirar el último valor en la bitácora y grabar el audio con uno distinto (65 o 75), salvo que Paul haya resembrado.
5. Abrir `/app` una vez en el computador de la demo para que el visor 3D baje los modelos (unos 30 MB, entre 15 y 35 s la primera vez; después quedan guardados).
6. Pestañas abiertas en este orden: `/app/jueces`, `/app/bitacora`, `/app`.
   Disparar el resumen del día para que se vea en "Mensajes en vivo": `curl -X POST $API/whatsapp/resumen -H "X-Api-Key: $LLAVE"`.
7. Para ensayar se puede repetir el cambio: cada ensayo crea un C-00X nuevo con sus choques. Antes de la demo final, Paul resiembra la base (`make sembrar`, solo él y avisando).

## Pasos

| # | Acción | Qué debe verse | Si falla |
| --- | --- | --- | --- |
| 1 | Presentador muestra `/app`: "Cargamos los modelos de arquitectura, estructura y clima de un edificio real. El motor ya encontró los choques entre especialidades." | Contadores Urgentes, Por revisar, Resueltos y la primera tarjeta | Recargar; si la API no responde, seguir con la bitácora de un ensayo |
| 2 | Abre `/app/jueces`: "Cada especialista se registra escaneando su QR. No instala nada." | Tres QR y los registrados por rol | — |
| 3 | Calculista envía el audio | En "Mensajes en vivo": el audio transcrito y, en 10 a 20 s, la respuesta "Quedó registrado el cambio C-00X… N conflictos nuevos con clima" | Escribir el mismo texto como Estructura en "Mensajes en vivo" |
| 4 | "Solo se avisa a quien le afecta." Clima muestra su teléfono | Aviso a Clima con borde naranja en pantalla; a Calculista y Arquitectura no les llega nada | Mostrar el aviso en pantalla |
| 5 | Clima responde "recibido" | "Gracias. Quedó registrado tu acuse de recibo de C-00X" | Escribir "recibido" como Clima en pantalla |
| 6 | Abre `/app/bitacora`: "Todo queda registrado: quién pidió, por qué canal, a quién se avisó y quién confirmó. Y el jefe recibe el resumen del día por WhatsApp sin pedirlo." | Tarjeta del C-00X con Pidió, Conflictos nuevos, Se avisó a, Confirmó recibo; el resumen del día quedó en Mensajes en vivo | — |
| 7 | Clic en el primer H-xxxx del cambio: "Aquí está la viga que cambió el calculista, en naranja, atravesando los ductos de clima." | La bandeja abre "Nuevo, por el cambio C-00X: Una viga choca con N ductos de clima" y el visor 3D muestra la viga con su alto nuevo | Buscarlo en Urgentes. Si el 3D no carga, seguir con la tarjeta; si se giró de más, "Volver al choque" |
| 8 | "Proponer alternativas": "El agente propone del catálogo; el motor prueba cada una en una copia del modelo y calcula el costo." | Alternativas con choques nuevos y costo en pesos; la pasada con refuerzo marcada para el calculista | Si tarda más de 30 s, seguir al paso 9 |
| 9 | "Redactar la consulta" y "Aprobar y avisar a Clima" | Consulta RDI redactada; aviso "Aprobado. Clima recibirá la consulta" | — |
| 10 | Volver a `/app/bitacora` | En el C-00X aparece "Aprobó el coordinador" con la hora | — |

Cierre en una frase: "La IA lee, propone y redacta; el código calcula y verifica; la persona aprueba."

## Las cinco preguntas del jurado

| Pregunta | Respuesta corta |
| --- | --- |
| ¿Quién es su dueño? | El coordinador de proyecto o BIM. |
| ¿Cómo actúa? | Al subir un proyecto y con cada cambio que llega por WhatsApp (audio, texto o foto) o una revisión nueva. |
| ¿Hasta dónde llega sola? | Detecta, propone, verifica y redacta. No envía ni aprueba sin el coordinador. Lo que toca estructura va al calculista. |
| ¿Cómo se corrige? | Cada descarte con motivo se vuelve regla para el agente; cada hallazgo muestra su evidencia (elementos, piso, penetración). |
| ¿Qué necesita en una empresa real? | Modelos o planos por especialidad, la lista de especialistas con su WhatsApp y una tabla de precios unitarios. |

## Preguntas probables

- **¿Por qué esta arquitectura?** El motor es determinista (IfcOpenShell): la geometría y los choques los calcula código, no la IA. La IA solo interpreta el mensaje, propone del catálogo y redacta. Detalle en `docs/DECISIONES.md`.
- **¿Cómo escala?** La detección inicial se precalcula una vez por revisión; cada cambio re-detecta solo los elementos cercanos, por eso responde en segundos. El motor corre con los modelos en memoria (Railway); la web y la API de lectura, en Vercel; los datos, en Supabase.
- **¿Y si la IA se equivoca?** Ningún cambio de geometría se acepta sin que el motor lo verifique, y nada sale a un especialista sin aprobación del coordinador. Si no entiende el mensaje, pregunta: en la prueba real del sábado un audio llegó transcrito sin el piso, el agente encontró una viga con ese nombre en cada piso y pidió aclarar cuál antes de tocar nada (C-005 en la bitácora, por si piden verlo).
- **¿Qué pasa con los datos personales?** Los teléfonos se usan solo en la demo; en pantalla se ven los últimos 4 dígitos y `DELETE /especialistas` los borra al terminar.

## Después de la demo

1. `DELETE /especialistas` (borra teléfonos y mensajes de los jueces).
2. Revocar todas las llaves compartidas por chat durante el evento (Anthropic, Groq, Meta —token y verify token del webhook—, Supabase service key).
