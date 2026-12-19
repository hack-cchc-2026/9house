import { detalle, nombreEspecialidad, nombrePiso, titulo, type Grupo } from "@/lib/hallazgos";

const ESTADO: Record<string, string> = {
  aprobado: "Aprobado", descartado: "Descartado", enviado: "Enviado", respondido: "Respondido",
};

export function FilaGrupo({ grupo, elegido, alElegir }: { grupo: Grupo; elegido: boolean; alElegir: () => void }) {
  const resuelto = grupo.pendientes.length === 0;
  const marca = { alta: "bg-alerta", media: "bg-principal", baja: "bg-borde" }[grupo.severidad];
  return (
    <li>
      <button onClick={alElegir} aria-current={elegido}
        className={`flex w-full items-stretch gap-4 rounded-xl px-3 py-3 text-left hover:bg-white focus-visible:outline-3 focus-visible:outline-principal ${elegido ? "bg-white" : ""}`}>
        <span aria-hidden className={`w-1.5 shrink-0 rounded-full ${marca}`} />
        <span className="min-w-0 flex-1">
          <span className="block text-base font-medium sm:text-lg">{titulo(grupo)}</span>
          <span className="block text-sm text-tenue">
            {nombrePiso(grupo.piso)}. {resuelto
              ? ESTADO[grupo.hallazgos[0].estado] ?? grupo.hallazgos[0].estado
              : `Le toca a ${nombreEspecialidad(grupo.responsable)}.`} {detalle(grupo)}
          </span>
        </span>
      </button>
    </li>
  );
}
