"use client";

import { useEffect, useState } from "react";

import { aprobarHallazgo, descartarHallazgo, listarHallazgos, type Hallazgo } from "@/lib/api";

const ETIQUETA_TIPO: Record<string, string> = {
  viga_ducto: "Viga contra ducto",
  losa_sin_pasada: "Losa sin pasada",
  cielo_bajo_altura: "Cielo bajo la altura mínima",
  muro_sobre_pilar: "Muro sobre pilar",
  vano_distinto: "Vano distinto",
  holgura_mantencion: "Holgura de mantención",
};

const ESTILO_SEVERIDAD: Record<Hallazgo["severidad"], string> = {
  alta: "bg-alerta/10 text-alerta ring-alerta/30",
  media: "bg-principal/10 text-principal ring-principal/30",
  baja: "bg-borde text-tenue ring-borde",
};

export function Bandeja() {
  const [hallazgos, setHallazgos] = useState<Hallazgo[]>([]);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let vigente = true;
    listarHallazgos()
      .then((lista) => vigente && setHallazgos(lista))
      .catch((e: Error) =>
        vigente && setError(`No pudimos cargar los hallazgos (${e.message}). ¿Está corriendo la API?`))
      .finally(() => vigente && setCargando(false));
    return () => {
      vigente = false;
    };
  }, []);

  const reemplazar = (nuevo: Hallazgo) =>
    setHallazgos((lista) => lista.map((h) => (h.id === nuevo.id ? nuevo : h)));

  if (cargando) return <p className="p-4 text-sm text-tenue">Cargando hallazgos…</p>;
  if (error) return <p role="alert" className="m-4 rounded-md bg-alerta/10 p-3 text-sm text-alerta">{error}</p>;

  return (
    <ul className="divide-y divide-borde">
      {hallazgos.map((h) => (
        <FilaHallazgo key={h.id} hallazgo={h} alCambiar={reemplazar} />
      ))}
    </ul>
  );
}

function FilaHallazgo({ hallazgo: h, alCambiar }: { hallazgo: Hallazgo; alCambiar: (h: Hallazgo) => void }) {
  const [descartando, setDescartando] = useState(false);
  const [motivo, setMotivo] = useState("");
  const [ocupado, setOcupado] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const pendiente = h.estado === "propuesto";

  const ejecutar = async (accion: () => Promise<Hallazgo>) => {
    setOcupado(true);
    setError(null);
    try {
      alCambiar(await accion());
      setDescartando(false);
      setMotivo("");
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setOcupado(false);
    }
  };

  return (
    <li className="space-y-2 p-4">
      <div className="flex flex-wrap items-center gap-2">
        <span className="font-mono text-xs text-tenue">{h.id}</span>
        <span className={`rounded-full px-2 py-0.5 text-xs font-medium ring-1 ${ESTILO_SEVERIDAD[h.severidad]}`}>
          {h.severidad}
        </span>
        <span className="ml-auto rounded-full bg-borde px-2 py-0.5 text-xs text-tenue">{h.estado}</span>
      </div>
      <p className="font-medium">{ETIQUETA_TIPO[h.tipo] ?? h.tipo}{h.piso ? ` · ${h.piso}` : ""}</p>
      {h.observacion && <p className="text-sm text-tenue">{h.observacion}</p>}
      <p className="text-xs text-tenue">Responsable: <span className="text-texto">{h.responsable ?? "sin asignar"}</span></p>
      {h.motivo && <p className="text-xs text-tenue">Motivo del descarte: {h.motivo}</p>}

      {pendiente && !descartando && (
        <div className="flex gap-2 pt-1">
          <button disabled={ocupado} onClick={() => ejecutar(() => aprobarHallazgo(h.id))}
            className="rounded-md bg-principal px-3 py-1.5 text-sm font-medium text-white hover:bg-principal/90 disabled:opacity-50">
            Aprobar
          </button>
          <button disabled={ocupado} onClick={() => setDescartando(true)}
            className="rounded-md border border-borde px-3 py-1.5 text-sm hover:bg-borde/50 disabled:opacity-50">
            Descartar
          </button>
        </div>
      )}

      {pendiente && descartando && (
        <form className="flex flex-col gap-2 pt-1 sm:flex-row"
          onSubmit={(e) => { e.preventDefault(); ejecutar(() => descartarHallazgo(h.id, motivo)); }}>
          <label className="sr-only" htmlFor={`motivo-${h.id}`}>Motivo del descarte</label>
          <input id={`motivo-${h.id}`} autoFocus required value={motivo} onChange={(e) => setMotivo(e.target.value)}
            placeholder="¿Por qué se descarta?"
            className="flex-1 rounded-md border border-borde bg-white px-3 py-1.5 text-sm" />
          <div className="flex gap-2">
            <button type="submit" disabled={ocupado || !motivo.trim()}
              className="rounded-md bg-texto px-3 py-1.5 text-sm font-medium text-white disabled:opacity-50">
              Confirmar descarte
            </button>
            <button type="button" onClick={() => setDescartando(false)}
              className="rounded-md border border-borde px-3 py-1.5 text-sm">
              Cancelar
            </button>
          </div>
        </form>
      )}
      {error && <p role="alert" className="text-sm text-alerta">{error}</p>}
    </li>
  );
}
