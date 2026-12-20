// Indicador de pasos. Estructura tomada del Stepper de corr en 21st.dev
// (https://21st.dev/@corr/components/stepper), con los colores del proyecto y sin dependencias.
// En el teléfono los pasos van en columna; desde sm, en fila.

export type EstadoPaso = "hecho" | "actual" | "pendiente" | "guia";

export interface Paso {
  id: string;
  titulo: string;
  detalle?: React.ReactNode;
  estado: EstadoPaso;
}

const CIRCULO: Record<EstadoPaso, string> = {
  hecho: "border-principal bg-principal text-white",
  actual: "border-principal bg-white text-principal ring-4 ring-principal/15",
  pendiente: "border-borde bg-white text-tenue",
  guia: "border-principal bg-principal text-white",
};

const LEIDO: Record<EstadoPaso, string> = { hecho: "listo", actual: "siguiente", pendiente: "pendiente", guia: "paso" };

export function Pasos({ pasos }: { pasos: Paso[] }) {
  return (
    <ol className="grid gap-4 sm:grid-cols-[repeat(var(--pasos),minmax(0,1fr))] sm:gap-3"
      style={{ "--pasos": pasos.length } as React.CSSProperties}>
      {pasos.map((p, i) => {
        const ultimo = i === pasos.length - 1;
        return (
          <li key={p.id} className="relative flex gap-3 sm:flex-col">
            <div className="flex items-center gap-3 sm:gap-2">
              <span className={`flex size-8 shrink-0 items-center justify-center rounded-full border-2 text-sm font-semibold ${CIRCULO[p.estado]}`}>
                {p.estado === "hecho" ? <Visto /> : i + 1}
                {p.estado !== "guia" && <span className="sr-only">, {LEIDO[p.estado]}</span>}
              </span>
              {!ultimo && (
                <span aria-hidden className={`absolute top-8 bottom-[-1rem] left-[15px] w-0.5 sm:static sm:h-0.5 sm:w-auto sm:flex-1
                  ${{ hecho: "bg-principal", guia: "bg-principal/40", actual: "bg-borde", pendiente: "bg-borde" }[p.estado]}`} />
              )}
            </div>
            <div className="min-w-0 pb-1">
              <p className={`text-base font-medium leading-snug ${p.estado === "pendiente" ? "text-tenue" : "text-tinta"}`}>{p.titulo}</p>
              {p.detalle && <div className="mt-0.5 text-sm leading-5 text-tenue">{p.detalle}</div>}
            </div>
          </li>
        );
      })}
    </ol>
  );
}

function Visto() {
  return (
    <svg aria-hidden viewBox="0 0 16 16" className="size-4" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
      <path d="M3.5 8.5l3 3 6-7" />
    </svg>
  );
}
