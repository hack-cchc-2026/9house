// Lógica pura de la bandeja: agrupar, ordenar y decir cada hallazgo en lenguaje simple.
import type { Hallazgo, Severidad } from "@/lib/api";

export interface Grupo {
  clave: string;
  tipo: string;
  severidad: Severidad;
  piso?: string;
  responsable?: string;
  origenCambio?: string;
  hallazgos: Hallazgo[];
  pendientes: Hallazgo[];
  magnitudM: number | null;
}

const RANGO: Record<Severidad, number> = { alta: 0, media: 1, baja: 2 };

const NOMBRE_ESPECIALIDAD: Record<string, string> = {
  arquitectura: "Arquitectura",
  estructura: "Estructura",
  clima: "Clima",
  coordinador: "Coordinación",
};

const NOMBRE_PISO: Record<string, string> = { SS: "Subsuelo", N2a: "Estacionamientos, piso 2" };

export const nombreEspecialidad = (e?: string) => (e ? NOMBRE_ESPECIALIDAD[e] ?? e : "Sin asignar");

export function nombrePiso(piso?: string): string {
  if (!piso) return "Piso sin identificar";
  if (NOMBRE_PISO[piso]) return NOMBRE_PISO[piso];
  const n = /^N(\d+)$/.exec(piso);
  return n ? `Piso ${n[1]}` : piso;
}

// Los choques entre dos especialidades se agrupan por el primer elemento (la viga o
// la losa); así "una viga contra 12 ductos" es una sola decisión y no 12.
const SE_AGRUPA = new Set(["viga_ducto", "holgura_mantencion"]);

export function agrupar(hallazgos: Hallazgo[]): Grupo[] {
  const grupos = new Map<string, Hallazgo[]>();
  for (const h of hallazgos) {
    // Lo que nació de un cambio va en su propio grupo: es una decisión nueva,
    // no se mezcla con los choques que esa viga ya tenía.
    const clave = SE_AGRUPA.has(h.tipo) ? `${h.tipo}:${h.elementos[0]}:${h.origen_cambio ?? ""}` : h.id;
    grupos.set(clave, [...(grupos.get(clave) ?? []), h]);
  }
  return [...grupos.entries()]
    .map(([clave, lista]) => crearGrupo(clave, lista))
    .sort(
      (a, b) =>
        RANGO[a.severidad] - RANGO[b.severidad] ||
        b.hallazgos.length - a.hallazgos.length ||
        (b.magnitudM ?? 0) - (a.magnitudM ?? 0),
    );
}

function crearGrupo(clave: string, lista: Hallazgo[]): Grupo {
  const primero = lista[0];
  const magnitudes = lista.map(magnitud).filter((m): m is number => m !== null);
  return {
    clave,
    tipo: primero.tipo,
    severidad: lista.reduce((s, h) => (RANGO[h.severidad] < RANGO[s] ? h.severidad : s), primero.severidad),
    piso: primero.piso,
    responsable: primero.responsable,
    origenCambio: primero.origen_cambio || undefined,
    hallazgos: lista,
    pendientes: lista.filter((h) => h.estado === "propuesto"),
    magnitudM: magnitudes.length ? Math.max(...magnitudes) : null,
  };
}

function magnitud(h: Hallazgo): number | null {
  const e = h.evidencia ?? {};
  if (typeof e.penetracion_m === "number") return e.penetracion_m;
  if (typeof e.ancho_estructura_m === "number" && typeof e.ancho_arquitectura_m === "number") {
    return Math.abs(e.ancho_estructura_m - e.ancho_arquitectura_m);
  }
  if (typeof e.distancia_m === "number") return e.distancia_m;
  return null;
}

export const enCm = (m: number) => `${Math.round(m * 100)}\u00a0cm`; // sin corte entre número y unidad

const plural = (n: number, uno: string, varios: string) => (n === 1 ? uno : `${n} ${varios}`);

export function titulo(g: Grupo): string {
  const n = g.hallazgos.length;
  switch (g.tipo) {
    case "viga_ducto":
      return `Una viga choca con ${plural(n, "un ducto", "ductos")} de clima`;
    case "holgura_mantencion":
      return `${n === 1 ? "Un ducto queda" : `${n} ductos quedan`} sin espacio para mantención bajo una viga`;
    case "losa_sin_pasada":
      return "Un ducto atraviesa una losa que no tiene pasada";
    case "muro_sobre_pilar":
      return "Un muro se monta sobre un pilar";
    case "vano_distinto":
      return "Una puerta o ventana no calza con el hueco de estructura";
    case "cielo_bajo_altura":
      return "El cielo queda más bajo que la altura mínima";
    default:
      return g.tipo;
  }
}

export function detalle(g: Grupo): string | null {
  const h = g.hallazgos[0];
  const e = h.evidencia ?? {};
  if (g.tipo === "vano_distinto" && typeof e.ancho_arquitectura_m === "number" && typeof e.ancho_estructura_m === "number") {
    return `Arquitectura dibujó ${enCm(e.ancho_arquitectura_m)} y estructura ${enCm(e.ancho_estructura_m)}.`;
  }
  if (g.tipo === "holgura_mantencion" && typeof e.distancia_m === "number" && typeof e.minimo_m === "number") {
    return `Quedan ${enCm(e.distancia_m)} libres; se necesitan ${enCm(e.minimo_m)}.`;
  }
  if (g.magnitudM !== null) {
    return g.hallazgos.length > 1 ? `El cruce más profundo es de ${enCm(g.magnitudM)}.` : `Se cruzan ${enCm(g.magnitudM)}.`;
  }
  return h.observacion ?? null;
}

export function elementosDe(g: Grupo): string[] {
  return [...new Set(g.hallazgos.flatMap((h) => h.elementos))];
}

// El hallazgo sobre el que trabaja el agente dentro de un grupo: el pendiente
// de mayor magnitud (el cruce más profundo), o el primero si ya está resuelto.
export function principalDe(g: Grupo): Hallazgo {
  const lista = g.pendientes.length ? g.pendientes : g.hallazgos;
  return lista.reduce((mayor, h) => ((magnitud(h) ?? 0) > (magnitud(mayor) ?? 0) ? h : mayor), lista[0]);
}

const NOMBRE_ACCION: Record<string, string> = {
  subir_ducto: "Subir el ducto",
  desviar_ducto: "Pasar el ducto por debajo",
  bajar_cielo: "Bajar el cielo",
  pasada_con_refuerzo: "Pasada con refuerzo en la estructura",
};

export const nombreAccion = (a: string) => NOMBRE_ACCION[a] ?? a;

const PESOS = new Intl.NumberFormat("es-CL", { style: "currency", currency: "CLP", maximumFractionDigits: 0 });

export const enPesos = (clp: number) => PESOS.format(clp);
