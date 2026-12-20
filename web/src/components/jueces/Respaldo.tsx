"use client";

import { useState, type FormEvent } from "react";

import { hora, listarMensajes, simularMensaje, type Mensaje } from "@/lib/api";
import { nombreEspecialidad } from "@/lib/hallazgos";
import { useSondeo } from "@/lib/useSondeo";

const CADA_MS = 3000;
const ROLES = ["estructura", "clima", "arquitectura"] as const;
const EJEMPLO = "Bajamos la viga del eje 3 entre D y E del piso 3 a 70 cm";
const AVISOS = new Set(["aviso_cambio", "consulta", "recordatorio"]);

const cargar = () => listarMensajes(40);

export function Respaldo() {
  const { datos, error, recargar } = useSondeo(cargar, CADA_MS);
  const [rol, setRol] = useState<string>("estructura");
  const [texto, setTexto] = useState(EJEMPLO);
  const [enviando, setEnviando] = useState(false);
  const [falla, setFalla] = useState<string | null>(null);

  const enviar = async (e: FormEvent) => {
    e.preventDefault();
    if (!texto.trim() || enviando) return;
    setEnviando(true);
    setFalla(null);
    try {
      await simularMensaje(rol, texto.trim());
      setTexto("");
      await recargar();
    } catch (err) {
      setFalla(`No se envió: ${(err as Error).message}. Inténtalo de nuevo.`);
    } finally {
      setEnviando(false);
    }
  };

  const cronologicos = datos ? [...datos].reverse() : [];

  return (
    <section aria-labelledby="titulo-respaldo" className="rounded-2xl bg-white p-5 sm:p-6">
      <h2 id="titulo-respaldo" className="text-2xl font-semibold">Mensajes en vivo</h2>
      <p className="mt-1 text-base text-tenue">
        Todo lo que entra y sale por WhatsApp. Si WhatsApp falla, escribe aquí como si fueras ese especialista.
      </p>

      <form onSubmit={enviar} className="mt-4 flex flex-col gap-2 sm:flex-row">
        <label className="sr-only" htmlFor="rol-respaldo">Escribir como</label>
        <select id="rol-respaldo" value={rol} onChange={(e) => setRol(e.target.value)}
          className="rounded-xl border-2 border-borde bg-white px-3 py-3 text-base">
          {ROLES.map((r) => <option key={r} value={r}>{nombreEspecialidad(r)}</option>)}
        </select>
        <label className="sr-only" htmlFor="texto-respaldo">Mensaje</label>
        <input id="texto-respaldo" value={texto} onChange={(e) => setTexto(e.target.value)}
          placeholder="Escribe el mensaje" maxLength={500}
          className="min-w-0 flex-1 rounded-xl border-2 border-borde px-3 py-3 text-base" />
        <button type="submit" disabled={enviando || !texto.trim()}
          className="rounded-xl bg-principal px-5 py-3 text-base font-medium text-white hover:bg-principal-oscuro disabled:opacity-60 focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-principal">
          {enviando ? "El agente está respondiendo…" : "Enviar"}
        </button>
      </form>
      {falla && <p role="alert" className="mt-2 text-base text-alerta">{falla}</p>}
      {error && <p role="alert" className="mt-2 text-base text-alerta">No se pudieron leer los mensajes: {error}</p>}

      <ol aria-live="polite" className="mt-5 max-h-[60vh] space-y-3 overflow-y-auto">
        {cronologicos.length === 0 && datos && (
          <li className="text-lg text-tenue">Todavía no hay mensajes. Escanea un QR o envía uno desde aquí.</li>
        )}
        {agrupar(cronologicos).map((g) => <Hilo key={g[0].id} mensajes={g} />)}
      </ol>
    </section>
  );
}

// Mensajes seguidos del mismo lado y rol van juntos, con un solo avatar y encabezado.
// Estructura del Chat Bubble Thread de bundui en 21st.dev (https://21st.dev/@bundui/components/bubble6).
function agrupar(mensajes: Mensaje[]): Mensaje[][] {
  return mensajes.reduce<Mensaje[][]>((grupos, m) => {
    const ultimo = grupos.at(-1);
    const previo = ultimo?.at(-1);
    return previo && previo.direccion === m.direccion && previo.rol === m.rol
      ? [...grupos.slice(0, -1), [...ultimo!, m]]
      : [...grupos, [m]];
  }, []);
}

const INICIALES: Record<string, string> = { arquitectura: "Ar", estructura: "Es", clima: "Cl", coordinador: "Co" };

function Hilo({ mensajes }: { mensajes: Mensaje[] }) {
  const [primero] = mensajes;
  const entra = primero.direccion === "entrante";
  const rol = nombreEspecialidad(primero.rol ?? undefined);
  const telefono = primero.telefono?.startsWith("…") ? ` (${primero.telefono})` : "";
  return (
    <li className={`flex items-end gap-2 ${entra ? "justify-start" : "justify-end"}`}>
      {entra && (
        <span aria-hidden className="flex size-9 shrink-0 items-center justify-center rounded-full bg-tinta text-sm font-semibold text-white">
          {INICIALES[primero.rol ?? ""] ?? "?"}
        </span>
      )}
      <div className={`flex max-w-[85%] flex-col gap-1 ${entra ? "items-start" : "items-end"}`}>
        <p className="px-1 text-sm text-tenue">
          {entra ? `${rol}${telefono}` : `Compatibiliza a ${rol}`}, <span className="tabular-nums">{hora(primero.creado_en)}</span>
        </p>
        {mensajes.map((m) => <Burbuja key={m.id} m={m} entra={entra} />)}
      </div>
    </li>
  );
}

function Burbuja({ m, entra }: { m: Mensaje; entra: boolean }) {
  const fondo = entra ? "bg-hormigon" : AVISOS.has(m.tipo) ? "border-2 border-alerta bg-white" : "bg-principal text-white";
  return (
    <p className={`whitespace-pre-line rounded-2xl px-4 py-2.5 text-base ${entra ? "rounded-bl-md" : "rounded-br-md"} ${fondo}`}>
      {m.texto || (m.tipo === "audio" ? "Audio" : m.tipo)}
    </p>
  );
}
