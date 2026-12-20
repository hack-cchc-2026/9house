"use client";

import { useSearchParams } from "next/navigation";
import { useEffect, useMemo, useRef, useState } from "react";

import { Contadores, type Filtro } from "@/components/bandeja/Contadores";
import { FilaGrupo } from "@/components/bandeja/FilaGrupo";
import { TarjetaDecision } from "@/components/bandeja/TarjetaDecision";
import { Visor } from "@/components/Visor";
import { aprobarHallazgo, descartarHallazgo, listarHallazgos, type Hallazgo } from "@/lib/api";
import { agrupar, elementosDe, nombreEspecialidad, type Grupo } from "@/lib/hallazgos";

const DURACION_AVISO_MS = 4000;
// Lo que viene después se muestra de a poco: una lista de 90 filas no se lee.
const SIGUIENTES_VISIBLES = 6;

// La pestaña donde vive un grupo, para abrirlo directo desde un enlace (?h=H-1145).
function filtroDe(grupo: Grupo): Filtro {
  if (grupo.pendientes.length === 0) return "resueltos";
  return grupo.severidad === "alta" ? "urgentes" : "revisar";
}

function filtrar(grupos: Grupo[], filtro: Filtro): Grupo[] {
  if (filtro === "resueltos") return grupos.filter((g) => g.pendientes.length === 0);
  const pendientes = grupos.filter((g) => g.pendientes.length > 0);
  return filtro === "urgentes"
    ? pendientes.filter((g) => g.severidad === "alta")
    : pendientes.filter((g) => g.severidad !== "alta");
}

export function Bandeja() {
  const [hallazgos, setHallazgos] = useState<Hallazgo[]>([]);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [filtro, setFiltro] = useState<Filtro>("urgentes");
  const [elegida, setElegida] = useState<string | null>(null);
  const [ocupado, setOcupado] = useState(false);
  const [aviso, setAviso] = useState<string | null>(null);
  const [verTodos, setVerTodos] = useState(false);
  const visorRef = useRef<HTMLElement>(null);
  const pedido = useSearchParams().get("h");

  useEffect(() => {
    let vigente = true;
    listarHallazgos()
      .then((lista) => {
        if (!vigente) return;
        setHallazgos(lista);
        const grupo = pedido ? agrupar(lista).find((g) => g.hallazgos.some((h) => h.id === pedido)) : undefined;
        if (grupo) {
          setFiltro(filtroDe(grupo));
          setElegida(grupo.clave);
        }
      })
      .catch((e: Error) => vigente && setError(`No se pudieron cargar los hallazgos: ${e.message}. Recarga la página en un momento.`))
      .finally(() => vigente && setCargando(false));
    return () => { vigente = false; };
  }, [pedido]);

  useEffect(() => {
    if (!aviso) return;
    const t = setTimeout(() => setAviso(null), DURACION_AVISO_MS);
    return () => clearTimeout(t);
  }, [aviso]);

  const grupos = useMemo(() => agrupar(hallazgos), [hallazgos]);
  const conteos = useMemo(() => ({
    urgentes: filtrar(grupos, "urgentes").length,
    revisar: filtrar(grupos, "revisar").length,
    resueltos: filtrar(grupos, "resueltos").length,
  }), [grupos]);
  const visibles = useMemo(() => filtrar(grupos, filtro), [grupos, filtro]);
  const actual = visibles.find((g) => g.clave === elegida) ?? (filtro === "resueltos" ? undefined : visibles[0]);
  const resto = visibles.filter((g) => g !== actual);
  const principales = resto.filter((g) => g.severidad !== "baja");
  const bajos = resto.filter((g) => g.severidad === "baja");

  const resolver = async (grupo: Grupo, accion: (id: string) => Promise<Hallazgo>, texto: string) => {
    setOcupado(true);
    try {
      const nuevos = await Promise.all(grupo.pendientes.map((h) => accion(h.id)));
      const porId = new Map(nuevos.map((h) => [h.id, h]));
      setHallazgos((lista) => lista.map((h) => porId.get(h.id) ?? h));
      setElegida(null);
      setAviso(texto);
    } catch (e) {
      setAviso(`No se guardó: ${(e as Error).message}. Inténtalo de nuevo.`);
    } finally {
      setOcupado(false);
    }
  };

  const elegirFiltro = (f: Filtro) => { setFiltro(f); setElegida(null); setVerTodos(false); };

  if (cargando) return <p className="p-6 text-lg text-tenue">Cargando hallazgos…</p>;
  if (error) return <p role="alert" className="m-4 rounded-xl bg-alerta/10 p-4 text-lg text-alerta">{error}</p>;

  return (
    <div className="mx-auto grid w-full max-w-7xl flex-1 gap-6 p-4 sm:p-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
      <div className="space-y-6">
        <Contadores conteos={conteos} activo={filtro} alElegir={elegirFiltro} />

        {actual ? (
          <TarjetaDecision key={actual.clave} grupo={actual} ocupado={ocupado}
            alAprobar={() => resolver(actual, aprobarHallazgo, `Aprobado. ${nombreEspecialidad(actual.responsable)} recibirá la consulta.`)}
            alDescartar={(motivo) => resolver(actual, (id) => descartarHallazgo(id, motivo), "Descartado. Quedó anotado el motivo.")}
            alVerEn3D={() => visorRef.current?.scrollIntoView({ behavior: "smooth" })}
            alActualizar={(nuevo) => setHallazgos((lista) => lista.map((h) => (h.id === nuevo.id ? nuevo : h)))} />
        ) : (
          <Vacio filtro={filtro} />
        )}

        {principales.length > 0 && (
          <section aria-labelledby="titulo-siguientes">
            <h2 id="titulo-siguientes" className="mb-2 text-lg font-semibold">
              {filtro === "resueltos" ? "Resueltos" : "Después"}
            </h2>
            <ul className="space-y-1">
              {(verTodos ? principales : principales.slice(0, SIGUIENTES_VISIBLES)).map((g) => (
                <FilaGrupo key={g.clave} grupo={g} elegido={false} alElegir={() => setElegida(g.clave)} />
              ))}
            </ul>
            {principales.length > SIGUIENTES_VISIBLES && (
              <button onClick={() => setVerTodos((v) => !v)}
                className="mt-2 w-full rounded-xl border-2 border-borde bg-white/60 px-4 py-3 text-base font-medium hover:bg-white focus-visible:outline-3 focus-visible:outline-principal">
                {verTodos ? "Mostrar menos" : `Ver los ${principales.length - SIGUIENTES_VISIBLES} restantes`}
              </button>
            )}
          </section>
        )}

        {bajos.length > 0 && (
          <details className="rounded-xl bg-white/60 p-3">
            <summary className="cursor-pointer text-lg font-medium">Baja prioridad ({bajos.length})</summary>
            <ul className="mt-2 space-y-1">
              {bajos.map((g) => (
                <FilaGrupo key={g.clave} grupo={g} elegido={false} alElegir={() => setElegida(g.clave)} />
              ))}
            </ul>
          </details>
        )}
      </div>

      <section ref={visorRef} aria-label="Visor 3D" className="lg:sticky lg:top-20 lg:h-[calc(100vh-7rem)]">
        <Visor elementos={actual ? elementosDe(actual) : []} origenCambio={actual?.origenCambio} />
      </section>

      <p role="status" aria-live="polite"
        className={`fixed inset-x-4 bottom-4 mx-auto max-w-md rounded-xl bg-tinta px-5 py-4 text-lg text-white shadow-lg transition-opacity motion-reduce:transition-none ${aviso ? "opacity-100" : "pointer-events-none opacity-0"}`}>
        {aviso}
      </p>
    </div>
  );
}

function Vacio({ filtro }: { filtro: Filtro }) {
  const texto: Record<Filtro, string> = {
    urgentes: "No queda nada urgente. Revisa la pestaña Por revisar.",
    revisar: "No queda nada por revisar.",
    resueltos: "Todavía no hay hallazgos resueltos. Aprueba o descarta uno en Urgentes.",
  };
  return <p className="rounded-2xl bg-white p-8 text-xl">{texto[filtro]}</p>;
}
