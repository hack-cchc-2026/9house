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

*(Completar a medida que se construye.)*
