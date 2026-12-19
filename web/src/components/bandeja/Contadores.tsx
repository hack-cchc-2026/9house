export type Filtro = "urgentes" | "revisar" | "resueltos";

const TEXTO: Record<Filtro, string> = { urgentes: "Urgentes", revisar: "Por revisar", resueltos: "Resueltos" };

export function Contadores({ conteos, activo, alElegir }: {
  conteos: Record<Filtro, number>;
  activo: Filtro;
  alElegir: (f: Filtro) => void;
}) {
  return (
    <div role="tablist" aria-label="Filtrar hallazgos" className="grid grid-cols-3 gap-2">
      {(Object.keys(TEXTO) as Filtro[]).map((f) => {
        const elegido = f === activo;
        const urgente = f === "urgentes" && conteos.urgentes > 0;
        return (
          <button key={f} role="tab" aria-selected={elegido} onClick={() => alElegir(f)}
            className={`rounded-xl border-2 px-3 py-3 text-left transition-colors focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-principal
              ${elegido ? "border-tinta bg-white" : "border-transparent bg-white/60 hover:bg-white"}`}>
            <span className={`block text-3xl font-semibold tabular-nums sm:text-4xl ${urgente ? "text-alerta" : "text-tinta"}`}>
              {conteos[f]}
            </span>
            <span className="block text-sm text-tenue sm:text-base">{TEXTO[f]}</span>
          </button>
        );
      })}
    </div>
  );
}
