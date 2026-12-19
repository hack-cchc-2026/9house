"use client";

import { useState } from "react";

import {
  proponerAlternativas, redactarHallazgo, verificarAlternativa, type Alternativa, type Hallazgo,
} from "@/lib/api";
import { enPesos, nombreAccion } from "@/lib/hallazgos";

// Lo que el agente deja listo antes de que el coordinador decida: la consulta
// redactada y las alternativas del catálogo, con lo que el motor verificó.
// Nada de esto envía ni aprueba: son los botones grandes de la tarjeta.
export function Agente({ hallazgo, deVarios, alActualizar }: {
  hallazgo: Hallazgo;
  deVarios: boolean;
  alActualizar: (h: Hallazgo) => void;
}) {
  const [ocupado, setOcupado] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const correr = async (clave: string, tarea: () => Promise<Hallazgo>) => {
    setOcupado(clave);
    setError(null);
    try {
      alActualizar(await tarea());
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setOcupado(null);
    }
  };

  const verificar = (alt: Alternativa) =>
    correr(alt.id, async () => {
      const v = await verificarAlternativa(hallazgo.id, alt);
      const verificada = { ...alt, parametros: v.parametros, resuelve: v.resuelve,
        choques_nuevos: v.choques_nuevos, costo_clp: v.costo.costo_clp };
      return { ...hallazgo, alternativas: (hallazgo.alternativas ?? []).map((a) => (a.id === alt.id ? verificada : a)) };
    });

  const alternativas = hallazgo.alternativas;
  const boton = "min-h-12 rounded-xl border-2 border-principal bg-white px-4 text-base font-medium text-principal hover:bg-principal hover:text-white disabled:opacity-50";

  return (
    <section aria-label="Trabajo del agente" className="mt-6 space-y-4 border-t border-borde pt-5">
      {deVarios && (
        <p className="text-sm text-tenue">Sobre el cruce más profundo del grupo ({hallazgo.id}).</p>
      )}

      {hallazgo.consulta ? (
        <div>
          <h3 className="text-base font-semibold">
            Consulta lista para enviar
            {hallazgo.requiere_revision && (
              <span className="ml-2 rounded-full bg-alerta/10 px-2 py-0.5 text-sm font-medium text-alerta">Requiere revisión</span>
            )}
          </h3>
          {hallazgo.observacion && <p className="mt-1 text-base text-tenue">{hallazgo.observacion}</p>}
          <blockquote className="mt-2 rounded-xl bg-hormigon p-3 text-base break-words">{hallazgo.consulta}</blockquote>
        </div>
      ) : (
        <button className={boton} disabled={ocupado !== null}
          onClick={() => correr("redactar", () => redactarHallazgo(hallazgo.id))}>
          {ocupado === "redactar" ? "Redactando…" : "Redactar la consulta"}
        </button>
      )}

      {alternativas === undefined ? (
        <button className={`${boton} ml-0 sm:ml-2`} disabled={ocupado !== null}
          onClick={() => correr("proponer", () => proponerAlternativas(hallazgo.id))}>
          {ocupado === "proponer" ? "Buscando y verificando…" : "Proponer alternativas"}
        </button>
      ) : alternativas.length === 0 ? (
        <p className="text-base text-tenue">
          El catálogo no tiene una solución automática para este tipo de conflicto: la define el especialista.
        </p>
      ) : (
        <div>
          <h3 className="text-base font-semibold">Alternativas</h3>
          <ul className="mt-2 space-y-2">
            {alternativas.map((alt) => (
              <FilaAlternativa key={alt.id} alt={alt} ocupado={ocupado} alVerificar={() => verificar(alt)} />
            ))}
          </ul>
          <p className="mt-2 text-sm text-tenue">Costos con precios de ejemplo.</p>
        </div>
      )}

      {error && <p role="alert" className="rounded-xl bg-alerta/10 p-3 text-base text-alerta">{error}</p>}
    </section>
  );
}

function FilaAlternativa({ alt, ocupado, alVerificar }: {
  alt: Alternativa;
  ocupado: string | null;
  alVerificar: () => void;
}) {
  const calculista = alt.requiere === "calculista";
  const verificada = typeof alt.choques_nuevos === "number";
  const etiqueta = "rounded-full px-2 py-0.5 text-sm font-medium";
  return (
    <li className="rounded-xl border border-borde p-3">
      <div className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
        <p className="text-base font-semibold">{nombreAccion(alt.accion)}</p>
        {typeof alt.costo_clp === "number" && <p className="text-base font-semibold tabular-nums">{enPesos(alt.costo_clp)}</p>}
      </div>
      {alt.justificacion && <p className="mt-1 text-base text-tenue">{alt.justificacion}</p>}
      <div className="mt-2 flex flex-wrap items-center gap-2">
        {calculista && <span className={`${etiqueta} bg-hormigon`}>Requiere calculista</span>}
        {verificada && (
          <>
            <span className={`${etiqueta} ${alt.resuelve === false ? "bg-alerta/10 text-alerta" : "bg-hormigon"}`}>
              {alt.resuelve === false ? "No resuelve el choque" : "Resuelve el choque"}
            </span>
            <span className={`${etiqueta} ${alt.choques_nuevos ? "bg-alerta/10 text-alerta" : "bg-hormigon"}`}>
              {alt.choques_nuevos === 0 ? "Sin choques nuevos"
                : alt.choques_nuevos === 1 ? "1 choque nuevo" : `${alt.choques_nuevos} choques nuevos`}
            </span>
          </>
        )}
        {!calculista && !verificada && (
          <button onClick={alVerificar} disabled={ocupado !== null}
            className="min-h-11 rounded-lg bg-tinta px-3 text-sm font-medium text-white disabled:opacity-50">
            {ocupado === alt.id ? "Verificando en el modelo…" : "Verificar en el modelo"}
          </button>
        )}
      </div>
    </li>
  );
}
