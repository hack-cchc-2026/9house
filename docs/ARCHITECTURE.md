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
| `canales/whatsapp.py` | Transporte: firma del webhook, envío y descarga de adjuntos por la API REST de Twilio. Es lo único que cambia si se pasa a la API de Meta |
| `canales/transcripcion.py` | Audio a texto (formato `/audio/transcriptions`) |
| `canales/servicio.py` | Las reglas: qué se hace con cada mensaje que entra y qué sale a quién |
| `agentes/interprete.py` | Ciclo con la API de Claude y cuatro herramientas |
| `agentes/elementos.py` | De "la viga del tercer piso" a un GlobalId |

Un mensaje que entra por `POST /webhooks/whatsapp`:

1. Se valida la firma de Twilio y se responde al tiro; el resto corre después del response.
2. Se guarda en `mensajes` y en la bitácora antes de cualquier otra cosa.
3. Trámites sin IA: registro por rol ("Soy calculista", el texto del QR), acuse ("recibido") y foto (evidencia, no se interpreta).
4. El audio se transcribe. El texto va al agente, que busca el elemento y llama a `registrar_cambio`.
5. `registrar_cambio` es la misma función que `POST /cambios`: el motor aplica el cambio en una copia, re-detecta y guarda los hallazgos.
6. Sale un aviso por especialidad afectada, y la respuesta al autor. A nadie más.

Lo que sale: aviso de cambio (automático, solo a afectados), consulta de un hallazgo (solo cuando el coordinador aprueba) y recordatorio a quien no acusa recibo. Sin credenciales de Twilio todo queda en modo de respaldo: los mensajes se guardan igual y la web los muestra desde `GET /mensajes`.

Para conectar el sandbox: en Twilio, "When a message comes in" apunta a `API_BASE_URL/webhooks/whatsapp` (POST). La API con los IFC (local o contenedor) es la que debe recibir el webhook, porque ahí corre la geometría.
