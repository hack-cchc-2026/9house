export type Filtro = "urgentes" | "revisar" | "resueltos";

// Tarjetas con ícono, número y una línea que explica qué cuentan.
// Estructura del Data Card de lailai0916 en 21st.dev (https://21st.dev/@lailai0916/components/data-card).
const TARJETA: Record<Filtro, { titulo: string; ayuda: string; icono: React.ReactNode }> = {
  urgentes: { titulo: "Urgentes", ayuda: "Frenan la obra", icono: <path d="M12 4l9 16H3L12 4zm0 6v4m0 3v.5" /> },
  revisar: { titulo: "Por revisar", ayuda: "Revisar antes de construir", icono: <path d="M4 6h16M4 12h10M4 18h7" /> },
  resueltos: { titulo: "Resueltos", ayuda: "Aprobados o descartados", icono: <path d="M5 12.5l4.5 4.5L19 7" /> },
};

export function Contadores({ conteos, activo, alElegir }: {
  conteos: Record<Filtro, number>;
  activo: Filtro;
  alElegir: (f: Filtro) => void;
}) {
  return (
    <div role="tablist" aria-label="Filtrar hallazgos" className="grid grid-cols-3 gap-2">
      {(Object.keys(TARJETA) as Filtro[]).map((f) => {
        const elegido = f === activo;
        const urgente = f === "urgentes" && conteos.urgentes > 0;
        const { titulo, ayuda, icono } = TARJETA[f];
        return (
          <button key={f} role="tab" aria-selected={elegido} onClick={() => alElegir(f)}
            className={`flex flex-col gap-2 rounded-xl border-2 px-3 py-3 text-left transition-colors focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-principal sm:flex-row sm:items-start sm:gap-3
              ${elegido ? "border-tinta bg-white" : "border-transparent bg-white/70 hover:bg-white"}`}>
            <span aria-hidden className={`flex size-9 shrink-0 items-center justify-center rounded-lg ${urgente ? "bg-alerta/10 text-alerta" : "bg-hormigon text-tenue"}`}>
              <svg viewBox="0 0 24 24" className="size-5" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">{icono}</svg>
            </span>
            <span className="min-w-0">
              <span className={`block text-3xl font-semibold leading-none tabular-nums sm:text-4xl ${urgente ? "text-alerta" : "text-tinta"}`}>
                {conteos[f]}
              </span>
              <span className="mt-1 block text-sm font-medium sm:text-base">{titulo}</span>
              <span className="hidden text-sm text-tenue sm:block">{ayuda}</span>
            </span>
          </button>
        );
      })}
    </div>
  );
}
