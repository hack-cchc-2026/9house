# Arquitectura

Cuatro piezas que se comunican por el contrato de `contrato/`:

| Pieza | Carpeta | Responsabilidad |
| --- | --- | --- |
| A. Motor del gemelo | `backend/motor/` | Cargar IFC, detectar choques y reglas, aplicar y verificar alternativas, costear, exportar BCF |
| B. Agentes | `backend/agentes/` | Interpretar audios y mensajes, redactar, proponer alternativas del catálogo |
| C. Canales | `web/`, `backend/canales/` | Bandeja del coordinador con visor 3D, WhatsApp de entrada y salida |
| D. Datos y demo | `data/`, `scripts/` | Modelos con errores plantados, revisión B, demo de punta a punta |

**Quién decide qué:** la IA lee, interpreta, propone y redacta. El código calcula geometría, choques y costos y verifica cada alternativa. La persona aprueba.

Flujo de un cambio: audio de WhatsApp → transcripción → agente intérprete (cambio del contrato) → motor genera la revisión y re-detecta lo afectado → agente propone alternativas → motor las verifica y costea → coordinador aprueba → WhatsApp al especialista.

## WhatsApp (pieza C, `backend/canales/`)

| Archivo | Qué hace |
| --- | --- |
| `canales/whatsapp.py` | Transporte sobre la API de la nube de WhatsApp Business (Graph API de Meta, con `requests`): verificación y firma del webhook, lectura de la notificación, envío y descarga de adjuntos. Es lo único que cambia si se cambia de proveedor |
| `canales/transcripcion.py` | Audio a texto (formato `/audio/transcriptions`) |
| `canales/servicio.py` | Las reglas: qué se hace con cada mensaje que entra y qué sale a quién |
| `agentes/interprete.py` | Ciclo con la API de Claude y cuatro herramientas |
| `agentes/elementos.py` | De "la viga del tercer piso" a un GlobalId |

Un mensaje que entra por `POST /webhooks/whatsapp`:

1. Se valida la firma de Meta (`X-Hub-Signature-256`, HMAC-SHA256 del cuerpo con el secreto de la app) y se responde 200 al tiro; el resto corre después del response. Los avisos de estado (entregado, leído) se aceptan y se ignoran; un reintento se descarta por el id del mensaje.
2. Se guarda en `mensajes` y en la bitácora antes de cualquier otra cosa.
3. Trámites sin IA: registro por rol ("Soy calculista", el texto del QR), acuse ("recibido") y foto (evidencia, no se interpreta).
4. El audio se transcribe. El texto va al agente, que busca el elemento y llama a `registrar_cambio`.
5. `registrar_cambio` es la misma función que `POST /cambios`: el motor aplica el cambio en una copia, re-detecta y guarda los hallazgos.
6. Sale un aviso por especialidad afectada, y la respuesta al autor. A nadie más.

Lo que sale: aviso de cambio (automático, solo a afectados), consulta de un hallazgo (solo cuando el coordinador aprueba) y recordatorio a quien no acusa recibo. Sin credenciales de WhatsApp todo queda en modo de respaldo: los mensajes se guardan igual y la web los muestra desde `GET /mensajes`.

Para conectarlo (developers.facebook.com, app de tipo Business con el producto WhatsApp):

1. En WhatsApp > Configuración de la API: copiar el id del número (`WHATSAPP_PHONE_NUMBER_ID`) y generar el token (`WHATSAPP_TOKEN`). El token temporal dura 24 horas; el de un usuario del sistema no vence.
2. En Configuración > Básica: copiar el secreto de la app (`WHATSAPP_APP_SECRET`).
3. En WhatsApp > Configuración > Webhook: URL `API_BASE_URL/webhooks/whatsapp`, token de verificación igual a `WHATSAPP_VERIFY_TOKEN`, y suscribir el campo `messages`. Meta llama al `GET` de esa ruta y espera de vuelta el reto.
4. `WHATSAPP_NUMERO` es el número visible, para los enlaces `wa.me` de los QR.

Dos límites de Meta que importan en la demo. La **ventana de 24 horas**: solo se puede escribir texto libre a quien nos escribió en las últimas 24 horas; por eso el QR hace que el especialista mande el primer mensaje, y un aviso fuera de la ventana queda `fallido` (código 131047) y se ve en pantalla. El **número de prueba**: solo entrega a un máximo de 5 teléfonos verificados en el panel (código 131030 para el resto); para que un juez cualquiera reciba, hay que registrar un número propio en la app.

Los adjuntos entrantes llegan como un id; se piden a la Graph API con el token, que devuelve una URL temporal, y el token solo se presenta a hosts de Meta. La API con los IFC (local o contenedor) es la que debe recibir el webhook, porque ahí corre la geometría.
