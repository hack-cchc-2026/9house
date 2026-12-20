import { detalle, nombreEspecialidad, nombrePiso, titulo, type Grupo } from "@/lib/hallazgos";

// Resueltos: estado y motivo como etiquetas, como el Audit Log de corr en 21st.dev
// (https://21st.dev/@corr/components/audit-log). El motivo de un descarte es la regla que aprende el agente.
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
            {nombrePiso(grupo.piso)}. {!resuelto && `Le toca a ${nombreEspecialidad(grupo.responsable)}.`} {detalle(grupo)}
          </span>
          {resuelto && <Etiquetas grupo={grupo} />}
        </span>
      </button>
    </li>
  );
}

function Etiquetas({ grupo }: { grupo: Grupo }) {
  const { estado, motivo } = grupo.hallazgos[0];
  const descartado = estado === "descartado";
  return (
    <span className="mt-1.5 flex flex-wrap items-center gap-1.5 text-sm">
      <span className={`rounded-full border px-2.5 py-0.5 font-medium ${descartado ? "border-borde text-tenue" : "border-principal/30 bg-principal/10 text-principal"}`}>
        {ESTADO[estado] ?? estado}
      </span>
      {descartado && motivo && <span className="rounded-full border border-borde px-2.5 py-0.5 text-tenue">Regla: {motivo}</span>}
    </span>
  );
}
