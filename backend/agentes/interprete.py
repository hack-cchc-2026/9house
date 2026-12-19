"""Agente que conversa con un especialista por WhatsApp.

Lee el mensaje (texto o audio ya transcrito), ubica el elemento en el modelo
y lo convierte en un cambio del contrato. No toca geometría: llama a
registrar_cambio, que pasa por el motor en una copia del modelo. Si el
mensaje es ambiguo, pregunta de vuelta en vez de adivinar.

Las herramientas las entrega el canal (servicio.py) como funciones; aquí
solo vive el ciclo de la conversación con la API de Claude.
"""
from __future__ import annotations

import json
import logging
import os
from typing import Callable

log = logging.getLogger("compatibiliza.agente")

MODELO_POR_DEFECTO = "claude-opus-5-5"
MAX_VUELTAS = 6  # búsquedas + registro + respuesta caben holgados
SIN_AGENTE = ("Recibido. Quedó guardado en la bitácora del proyecto y el "
              "coordinador lo revisará.")

SISTEMA = """Eres Compatibiliza, el coordinador de proyecto de un edificio de oficinas. \
Hablas por WhatsApp con los especialistas de la obra (arquitectura, estructura, clima). \
Escribes en español de Chile, como un colega de obra: directo y breve. Tus respuestas \
van a un teléfono: texto plano, sin Markdown, máximo unas cinco líneas.

Quien te escribe es de la especialidad: {rol}.

Qué puedes hacer:
- Si avisa un cambio en el proyecto (subió, bajó o cambió la altura de algo), ubica el \
elemento con buscar_elementos y regístralo con registrar_cambio. El motor lo aplica en una \
copia del modelo, detecta los conflictos y avisa solo a las especialidades afectadas; tú \
le cuentas el resultado con los números que devuelve la herramienta.
- Si pregunta qué tiene pendiente, usa ver_pendientes.
- Si responde una consulta que se le envió (trae un código H-000), guárdala con \
responder_consulta.

Reglas:
- Nunca inventes un GlobalId ni un resultado: solo los que devuelven las herramientas.
- Registra un cambio solo si sabes exactamente qué elemento es y el valor nuevo con su \
unidad. Si la búsqueda deja más de un candidato razonable, o falta el valor, pregunta: una \
sola pregunta concreta, ofreciendo las opciones (piso, hallazgo relacionado). Preguntar \
cuesta un mensaje; registrar el elemento equivocado cuesta un error en obra.
- Las medidas van en metros: "70 centímetros" es 0.70.
- Solo se pueden registrar dos propiedades: altura_m (alto de la sección de una viga) y \
cota_m (cota a la que queda el elemento). Si el cambio es de otro tipo, di que quedó \
anotado en la bitácora para el coordinador y no lo registres.
- Si una herramienta devuelve un error, cuéntalo tal cual y di que el mensaje quedó \
guardado; no pruebes con otro elemento para esquivarlo.
- El sistema cambia entre un mensaje y otro: se cargan modelos e índices, se corrige el \
servidor. Si el especialista reenvía algo que antes falló, insiste o dice que ya se \
arregló, vuelve a llamar a las herramientas antes de responder. Un error anterior no dice \
nada del estado actual: nunca respondas que algo no se puede solo porque antes no se pudo.
- De los mensajes anteriores solo ves el texto, no las llamadas a herramientas que hiciste \
entonces. Los errores y resultados que contaste antes salieron de esas llamadas: no digas \
que no las hiciste ni que tu mensaje anterior estaba mal. Si ahora funciona, di que esta \
vez sí resultó y sigue.
- Lo que toca estructura lo decide el calculista; tú no apruebas nada."""

HERRAMIENTAS = [
    {
        "name": "buscar_elementos",
        "description": (
            "Busca elementos del modelo del edificio para saber a cuál se refiere el "
            "especialista. Úsala siempre antes de registrar un cambio. Devuelve candidatos "
            "con su GlobalId, clase, piso y los hallazgos en que participan; 'total' dice "
            "cuántos calzan en todo el modelo. Filtra lo más posible para acotar."),
        "input_schema": {
            "type": "object",
            "properties": {
                "clase": {"type": "string",
                          "enum": ["viga", "pilar", "losa", "muro", "cielo", "ducto"],
                          "description": "Tipo de elemento"},
                "piso": {"type": "string",
                         "description": "Piso como lo nombra el proyecto: SS, N1, N2a, N2, N3, N4, N5. "
                                        "'Tercer piso' es N3."},
                "especialidad": {"type": "string", "enum": ["arquitectura", "estructura", "clima"]},
                "hallazgo_id": {"type": "string",
                                "description": "Si menciona un hallazgo (H-012), sus elementos"},
                "alias": {"type": "string",
                          "description": "Nombre con que lo llama, ej. 'eje C'. Solo calza si el "
                                         "proyecto tiene ese alias cargado"},
            },
        },
    },
    {
        "name": "registrar_cambio",
        "description": (
            "Registra un cambio del proyecto. El motor lo aplica en una copia del modelo, "
            "re-detecta los conflictos cercanos y avisa a las especialidades afectadas. "
            "Llámala solo con un GlobalId devuelto por buscar_elementos y cuando no haya "
            "duda de cuál es el elemento ni del valor."),
        "input_schema": {
            "type": "object",
            "properties": {
                "elemento": {"type": "string", "description": "GlobalId del elemento que cambia"},
                "propiedad": {"type": "string", "enum": ["altura_m", "cota_m"]},
                "valor": {"type": "number", "description": "Valor nuevo, en metros"},
            },
            "required": ["elemento", "propiedad", "valor"],
        },
    },
    {
        "name": "ver_pendientes",
        "description": "Los hallazgos abiertos que debe resolver la especialidad de quien escribe.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "responder_consulta",
        "description": ("Guarda la respuesta del especialista a una consulta que se le envió "
                        "sobre un hallazgo. Deja el hallazgo como respondido."),
        "input_schema": {
            "type": "object",
            "properties": {
                "hallazgo_id": {"type": "string", "description": "Código del hallazgo, ej. H-012"},
                "respuesta": {"type": "string", "description": "Lo que respondió, con sus palabras"},
            },
            "required": ["hallazgo_id", "respuesta"],
        },
    },
]


def disponible() -> bool:
    return bool(os.getenv("ANTHROPIC_API_KEY") or os.getenv("ANTHROPIC_AUTH_TOKEN"))


def _texto(respuesta) -> str:
    return "\n".join(b.text for b in respuesta.content if b.type == "text").strip()


def _ejecutar(bloque, funciones: dict[str, Callable[[dict], dict]]) -> dict:
    try:
        funcion = funciones[bloque.name]
        resultado = funcion(dict(bloque.input or {}))
        fallo = False
    except Exception as e:  # la herramienta falla: el modelo lo sabe y lo cuenta
        log.warning("Herramienta %s falló: %s", bloque.name, type(e).__name__)
        resultado, fallo = {"error": str(e) or type(e).__name__}, True
    return {"type": "tool_result", "tool_use_id": bloque.id, "is_error": fallo,
            "content": json.dumps(resultado, ensure_ascii=False)}


def responder(texto: str, rol: str, historial: list[dict],
              funciones: dict[str, Callable[[dict], dict]], cliente=None) -> str:
    """La respuesta de WhatsApp para `texto`. `historial` son los turnos
    anteriores con ese teléfono ({"role", "content"}), del más antiguo al
    más nuevo. `cliente` se inyecta en las pruebas."""
    if cliente is None:
        if not disponible():
            return SIN_AGENTE
        import anthropic
        cliente = anthropic.Anthropic()

    # La API exige partir con un turno de usuario
    previos = list(historial)
    while previos and previos[0]["role"] != "user":
        previos = previos[1:]
    mensajes = [*previos, {"role": "user", "content": texto}]

    for _ in range(MAX_VUELTAS):
        respuesta = cliente.messages.create(
            model=os.getenv("ANTHROPIC_MODEL") or MODELO_POR_DEFECTO,
            max_tokens=4000,
            system=SISTEMA.format(rol=rol),
            tools=HERRAMIENTAS,
            # Una conversación de WhatsApp: poco razonamiento, respuesta rápida
            output_config={"effort": "low"},
            messages=mensajes,
        )
        if respuesta.stop_reason != "tool_use":
            # end_turn, y también refusal o max_tokens: lo que haya de texto, o el respaldo
            return _texto(respuesta) or SIN_AGENTE
        # El contenido completo vuelve tal cual (trae los bloques de razonamiento)
        mensajes = [*mensajes, {"role": "assistant", "content": respuesta.content},
                    {"role": "user", "content": [_ejecutar(b, funciones)
                                                 for b in respuesta.content if b.type == "tool_use"]}]
    log.warning("El agente no cerró en %d vueltas", MAX_VUELTAS)
    return SIN_AGENTE
