"use client";

import Link from "next/link";

import { hora, listarBitacora, type Hito, type RegistroCambio } from "@/lib/api";
import { nombreEspecialidad } from "@/lib/hallazgos";
import { useSondeo } from "@/lib/useSondeo";

const CADA_MS = 5000;

const ORIGEN: Record<string, string> = {
  whatsapp_audio: "por audio de WhatsApp",
  whatsapp_texto: "por texto de WhatsApp",
  web: "desde la web",
};

export function Bitacora() {
  const { datos, error } = useSondeo(listarBitacora, CADA_MS);

  return (
    <div className="mx-auto w-full max-w-3xl flex-1 space-y-6 p-4 sm:p-6">
      <header>
        <h1 className="text-2xl font-semibold sm:text-3xl">Bitácora de cambios</h1>
        <p className="mt-1 text-lg text-tenue">
          Quién pidió cada cambio, a quién se avisó y quién lo confirmó. Es el respaldo para cobrar un adicional.
        </p>
      </header>

      {error && <p role="alert" className="rounded-xl bg-alerta/10 p-4 text-lg text-alerta">
        No se pudo cargar la bitácora: {error}. Se vuelve a intentar sola.</p>}
      {!datos && !error && <p className="text-lg text-tenue">Cargando la bitácora…</p>}
      {datos?.length === 0 && (
        <p className="rounded-2xl bg-white p-8 text-xl">
          Todavía no hay cambios. Manda un audio por WhatsApp como calculista, o usa el modo de respaldo en Jueces.
        </p>
      )}

      <ol className="space-y-4">
        {datos?.map((c) => <Registro key={c.id} cambio={c} />)}
      </ol>
    </div>
  );
}

function Registro({ cambio: c }: { cambio: RegistroCambio }) {
  const conflictos = c.hallazgos.length;
  return (
    <li className="rounded-2xl bg-white p-5 sm:p-6">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h2 className="text-xl font-semibold">{c.id}</h2>
        {c.en && <time dateTime={c.en} className="text-base text-tenue tabular-nums">{hora(c.en)}</time>}
      </div>
      <blockquote className="mt-2 border-l-4 border-borde pl-4 text-lg">«{c.texto}»</blockquote>

      <dl className="mt-4 grid gap-x-6 gap-y-3 text-base sm:grid-cols-2">
        <Dato titulo="Pidió">{nombreEspecialidad(c.pidio)}, {ORIGEN[c.origen] ?? c.origen}</Dato>
        <Dato titulo="Conflictos nuevos">
          {conflictos === 0 ? "Ninguno" : (
            <span className="text-alerta">
              {conflictos}:{" "}
              {c.hallazgos.slice(0, 4).map((h, i) => (
                <span key={h}>
                  {i > 0 && ", "}
                  <Link href={`/app?h=${h}`} className="underline underline-offset-2 hover:text-tinta">{h}</Link>
                </span>
              ))}
              {conflictos > 4 ? "…" : ""}
            </span>
          )}
        </Dato>
        <Dato titulo="Se avisó a">
          {c.afectados.length ? c.afectados.map(nombreEspecialidad).join(", ") : "Nadie (no hay afectados registrados)"}
        </Dato>
        <Dato titulo="Confirmó recibo">
          <Hitos hitos={c.acuses} vacio={c.afectados.length ? "Todavía nadie" : "No aplica"} />
        </Dato>
        <Dato titulo="Aprobó el coordinador">
          <Hitos hitos={c.aprobados} vacio="Nada todavía" />
        </Dato>
        {c.descartados.length > 0 && (
          <Dato titulo="Descartado">
            <Hitos hitos={c.descartados} vacio="" />
          </Dato>
        )}
      </dl>
    </li>
  );
}

function Dato({ titulo, children }: { titulo: string; children: React.ReactNode }) {
  return (
    <div>
      <dt className="text-sm text-tenue">{titulo}</dt>
      <dd className="font-medium">{children}</dd>
    </div>
  );
}

function Hitos({ hitos, vacio }: { hitos: Hito[]; vacio: string }) {
  if (!hitos.length) return <span className="font-normal text-tenue">{vacio}</span>;
  return (
    <ul>
      {hitos.map((h, i) => (
        <li key={i}>
          {h.hallazgo ? `${h.hallazgo}, ` : `${nombreEspecialidad(h.actor)}, `}
          <span className="tabular-nums">{hora(h.en)}</span>
          {h.motivo ? `: ${h.motivo}` : ""}
        </li>
      ))}
    </ul>
  );
}
