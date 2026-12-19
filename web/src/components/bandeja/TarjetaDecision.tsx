"use client";

import { useState } from "react";

import { Agente } from "@/components/bandeja/Agente";
import { Descarte } from "@/components/bandeja/Descarte";
import type { Hallazgo } from "@/lib/api";
import { detalle, nombreEspecialidad, nombrePiso, principalDe, titulo, type Grupo } from "@/lib/hallazgos";

// La pieza grande: una sola decisión, en palabras, con dos botones enormes.
export function TarjetaDecision({ grupo, ocupado, alAprobar, alDescartar, alVerEn3D, alActualizar }: {
  grupo: Grupo;
  ocupado: boolean;
  alAprobar: () => void;
  alDescartar: (motivo: string) => void;
  alVerEn3D: () => void;
  alActualizar: (h: Hallazgo) => void;
}) {
  const [descartando, setDescartando] = useState(false);
  const urgente = grupo.severidad === "alta";
  const texto = detalle(grupo);
  const especialidades = [...new Set(grupo.hallazgos.flatMap((h) => h.especialidades ?? []))];

  return (
    <article aria-labelledby="titulo-decision"
      className={`rounded-2xl border-l-8 bg-white p-5 shadow-[0_1px_0_var(--color-borde)] sm:p-7 ${urgente ? "border-alerta" : "border-principal"}`}>
      <p className="text-base text-tenue">
        {nombrePiso(grupo.piso)}{especialidades.length > 1 && `, entre ${especialidades.map(nombreEspecialidad).join(" y ")}`}
      </p>
      {grupo.origenCambio && (
        <p className="mt-2 inline-block rounded-md bg-alerta/10 px-2 py-1 text-base font-medium text-alerta">
          Nuevo, por el cambio {grupo.origenCambio}
        </p>
      )}
      <h2 id="titulo-decision" className="mt-2 text-2xl leading-tight font-semibold text-balance sm:text-4xl">
        {titulo(grupo)}
      </h2>
      {texto && <p className="mt-3 text-lg text-tenue">{texto}</p>}
      <p className="mt-4 text-lg">
        Le toca a <strong className="font-semibold">{nombreEspecialidad(grupo.responsable)}</strong>
      </p>

      <Agente hallazgo={principalDe(grupo)} deVarios={grupo.hallazgos.length > 1} alActualizar={alActualizar} />

      <div className="mt-6">
        {descartando ? (
          <Descarte ocupado={ocupado} alCancelar={() => setDescartando(false)}
            alConfirmar={(m) => { alDescartar(m); setDescartando(false); }} />
        ) : (
          <div className="grid gap-3 sm:grid-cols-[2fr_1fr]">
            <button onClick={alAprobar} disabled={ocupado}
              className="min-h-16 rounded-xl bg-principal px-6 text-xl font-semibold text-white hover:bg-principal-oscuro disabled:opacity-50 focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-tinta">
              {ocupado ? "Guardando…" : `Aprobar y avisar a ${nombreEspecialidad(grupo.responsable)}`}
            </button>
            <button onClick={() => setDescartando(true)} disabled={ocupado}
              className="min-h-16 rounded-xl border-2 border-borde bg-white px-6 text-xl font-medium hover:border-tinta disabled:opacity-50">
              Descartar
            </button>
          </div>
        )}
      </div>
      <button onClick={alVerEn3D} className="mt-4 text-base font-medium text-principal underline underline-offset-4 lg:hidden">
        Ver en 3D
      </button>
    </article>
  );
}
