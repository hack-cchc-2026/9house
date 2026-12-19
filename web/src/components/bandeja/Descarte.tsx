"use client";

import { useState } from "react";

const MOTIVOS_RAPIDOS = ["No es un choque real", "Ya está resuelto en obra", "Se acepta así", "Lo resuelve otra especialidad"];

export function Descarte({ ocupado, alConfirmar, alCancelar }: {
  ocupado: boolean;
  alConfirmar: (motivo: string) => void;
  alCancelar: () => void;
}) {
  const [otro, setOtro] = useState("");
  return (
    <div className="space-y-3">
      <p className="text-base font-medium">¿Por qué lo descartas?</p>
      <div className="flex flex-wrap gap-2">
        {MOTIVOS_RAPIDOS.map((m) => (
          <button key={m} disabled={ocupado} onClick={() => alConfirmar(m)}
            className="min-h-12 rounded-full border-2 border-borde bg-white px-4 text-base hover:border-tinta disabled:opacity-50">
            {m}
          </button>
        ))}
      </div>
      <form className="flex gap-2" onSubmit={(e) => { e.preventDefault(); if (otro.trim()) alConfirmar(otro.trim()); }}>
        <label htmlFor="motivo-otro" className="sr-only">Otro motivo</label>
        <input id="motivo-otro" value={otro} onChange={(e) => setOtro(e.target.value)} placeholder="Otro motivo"
          className="min-h-12 flex-1 rounded-xl border-2 border-borde bg-white px-4 text-base focus:border-tinta focus:outline-none" />
        <button type="submit" disabled={ocupado || !otro.trim()}
          className="min-h-12 rounded-xl bg-tinta px-4 text-base font-medium text-white disabled:opacity-40">
          Descartar
        </button>
      </form>
      <button onClick={alCancelar} className="text-base text-tenue underline underline-offset-4">Volver</button>
    </div>
  );
}
