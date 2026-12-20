"use client";

import Link from "next/link";

import { hora, listarBitacora, type Hito, type RegistroCambio } from "@/lib/api";
import { nombreEspecialidad } from "@/lib/hallazgos";
import { useSondeo } from "@/lib/useSondeo";
import { Pasos, type Paso } from "@/components/ui/Pasos";

const CADA_MS = 5000;

const ORIGEN: Record<string, string> = {
  whatsapp_audio: "por audio de WhatsApp",
  whatsapp_texto: "por texto de WhatsApp",
  web: "desde la web",
};

export function Bitacora() {
  const { datos, error } = useSondeo(listarBitacora, CADA_MS);

  return (
    <div className="mx-auto w-full max-w-3xl flex-1 space-y-6 p-4 sm:p-6">
      <header>
        <h1 className="text-2xl font-semibold sm:text-3xl">Bitácora de cambios</h1>
        <p className="mt-1 text-lg text-tenue">
          Quién pidió cada cambio, a quién se avisó y quién lo confirmó. Es el respaldo para cobrar un adicional.
        </p>
      </header>

      {error && <p role="alert" className="rounded-xl bg-alerta/10 p-4 text-lg text-alerta">
        No se pudo cargar la bitácora: {error}. Se vuelve a intentar sola.</p>}
      {!datos && !error && <p className="text-lg text-tenue">Cargando la bitácora…</p>}
      {datos?.length === 0 && (
        <p className="rounded-2xl bg-white p-8 text-xl">
          Todavía no hay cambios. Manda un audio por WhatsApp como calculista, o usa el modo de respaldo en Jueces.
        </p>
      )}

      {datos && porDia(datos).map(([dia, cambios]) => (
        <section key={dia} aria-label={dia} className="space-y-4">
          <Separador texto={dia} cantidad={cambios.length} />
          <ol className="space-y-4">
            {cambios.map((c) => <Registro key={c.id} cambio={c} />)}
          </ol>
        </section>
      ))}
    </div>
  );
}

// Los cambios se agrupan por día con un separador, como el Activity Timeline de 7ovr en 21st.dev
// (https://21st.dev/@olewandowski1/components/timeline-3).
const ZONA = "America/Santiago";
const CLAVE_DIA = new Intl.DateTimeFormat("en-CA", { timeZone: ZONA });
const NOMBRE_DIA = new Intl.DateTimeFormat("es-CL", { timeZone: ZONA, weekday: "long", day: "numeric", month: "long" });
const UN_DIA_MS = 86_400_000;

function nombreDia(iso: string): string {
  const clave = CLAVE_DIA.format(new Date(iso));
  if (clave === CLAVE_DIA.format(new Date())) return "Hoy";
  if (clave === CLAVE_DIA.format(new Date(Date.now() - UN_DIA_MS))) return "Ayer";
  const nombre = NOMBRE_DIA.format(new Date(iso));
  return nombre.charAt(0).toUpperCase() + nombre.slice(1);
}

function porDia(cambios: RegistroCambio[]): [string, RegistroCambio[]][] {
  return cambios.reduce<[string, RegistroCambio[]][]>((dias, c) => {
    const dia = c.en ? nombreDia(c.en) : "Sin fecha";
    const ultimo = dias.at(-1);
    return ultimo && ultimo[0] === dia
      ? [...dias.slice(0, -1), [dia, [...ultimo[1], c]]]
      : [...dias, [dia, [c]]];
  }, []);
}

function Separador({ texto, cantidad }: { texto: string; cantidad: number }) {
  return (
    <div className="flex items-center gap-3 text-base text-tenue">
      <span aria-hidden className="h-px flex-1 bg-borde" />
      <span className="font-medium text-tinta">{texto}</span>
      <span>{cantidad} {cantidad === 1 ? "cambio" : "cambios"}</span>
      <span aria-hidden className="h-px flex-1 bg-borde" />
    </div>
  );
}

function Registro({ cambio: c }: { cambio: RegistroCambio }) {
  const pasos = pasosDe(c);
  const siguiente = pasos.find((p) => p.estado === "actual");
  return (
    <li className="rounded-2xl bg-white p-5 sm:p-6">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h2 className="text-xl font-semibold">{c.id}</h2>
        <p className="text-base text-tenue">
          {siguiente ? <>Falta: <span className="font-medium text-tinta">{siguiente.titulo.toLowerCase()}</span></> : "Completo"}
          {c.en && <>{" · "}<time dateTime={c.en} className="tabular-nums">{hora(c.en)}</time></>}
        </p>
      </div>
      <blockquote className="mt-2 border-l-4 border-borde pl-4 text-lg">«{c.texto}»</blockquote>
      <div className="mt-5">
        <Pasos pasos={pasos} />
      </div>
    </li>
  );
}

type PasoCrudo = Omit<Paso, "estado"> & { listo: boolean };

// El recorrido de un cambio: el primer paso sin hacer queda marcado como el siguiente.
function pasosDe(c: RegistroCambio): Paso[] {
  const conflictos = c.hallazgos.length;
  const hayAfectados = c.afectados.length > 0;
  const afectados = c.afectados.map(nombreEspecialidad).join(", ");
  const crudos: PasoCrudo[] = [
    { id: "pidio", titulo: `Pidió ${nombreEspecialidad(c.pidio)}`, listo: true,
      detalle: ORIGEN[c.origen] ?? c.origen },
    { id: "conflictos", listo: true,
      titulo: conflictos === 0 ? "Sin conflictos" : `${conflictos} ${conflictos === 1 ? "conflicto" : "conflictos"}`,
      detalle: conflictos > 0 && <EnlacesHallazgos ids={c.hallazgos} /> },
    { id: "aviso", listo: true,
      titulo: hayAfectados ? `Se avisó a ${afectados}` : "Nadie que avisar",
      detalle: !hayAfectados && "No hay afectados registrados" },
    { id: "acuse", listo: !hayAfectados || c.acuses.length > 0,
      titulo: "Confirmar recibo",
      detalle: hayAfectados ? <Hitos hitos={c.acuses} vacio={`Esperando a ${afectados}`} /> : "No aplica" },
    { id: "aprobo", listo: c.aprobados.length > 0,
      titulo: "Aprobar la solución",
      detalle: <>
        <Hitos hitos={c.aprobados} vacio="El coordinador todavía no aprueba" />
        {c.descartados.length > 0 && <div className="mt-1">Descartado: <Hitos hitos={c.descartados} vacio="" /></div>}
      </> },
  ];
  const primero = crudos.findIndex((p) => !p.listo);
  return crudos.map(({ listo, ...p }, i) => ({
    ...p,
    estado: listo ? "hecho" : i === primero ? "actual" : "pendiente",
  }));
}

const MAX_ENLACES = 4;

function EnlacesHallazgos({ ids }: { ids: string[] }) {
  return (
    <span className="text-alerta">
      {ids.slice(0, MAX_ENLACES).map((h, i) => (
        <span key={h}>
          {i > 0 && ", "}
          <Link href={`/app?h=${h}`} className="whitespace-nowrap underline underline-offset-2 hover:text-tinta">{h}</Link>
        </span>
      ))}
      {ids.length > MAX_ENLACES ? "…" : ""}
    </span>
  );
}

function Hitos({ hitos, vacio }: { hitos: Hito[]; vacio: string }) {
  if (!hitos.length) return <span>{vacio}</span>;
  return (
    <ul className="text-tinta">
      {hitos.map((h, i) => (
        <li key={i}>
          {h.hallazgo ? `${h.hallazgo}, ` : `${nombreEspecialidad(h.actor)}, `}
          <span className="tabular-nums">{hora(h.en)}</span>
          {h.motivo ? `: ${h.motivo}` : ""}
        </li>
      ))}
    </ul>
  );
}
