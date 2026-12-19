// Cliente de la API de Compatibiliza. Tipos según contrato/hallazgo.schema.json.

export type Severidad = "alta" | "media" | "baja";
export type Estado = "propuesto" | "aprobado" | "descartado" | "enviado" | "respondido";

export interface Hallazgo {
  id: string;
  tipo: string;
  severidad: Severidad;
  elementos: string[];
  especialidades?: string[];
  piso?: string;
  responsable?: string;
  estado: Estado;
  motivo?: string;
  observacion?: string;
  evidencia?: Record<string, number | string | undefined>;
  consulta?: string;
  requiere_revision?: boolean;
  alternativas?: Alternativa[];
}

export interface Alternativa {
  id: string;
  accion: string;
  requiere: "coordinador" | "calculista";
  parametros?: Record<string, number>;
  justificacion?: string;
  // null: todavía no la verifica el motor
  choques_nuevos?: number | null;
  costo_clp?: number | null;
  resuelve?: boolean;
}

// Lo que devuelve el motor al verificar una alternativa en una copia del modelo.
export interface Verificacion {
  accion: string;
  parametros: Record<string, number>;
  resuelve: boolean;
  choques_nuevos: number;
  costo: { costo_clp: number };
}

// El navegador habla con /api (route handler de Next), que reenvía a la API con la llave.
export const API_BASE_URL = "/api";

async function pedir<T>(ruta: string, init?: RequestInit): Promise<T> {
  const r = await fetch(`${API_BASE_URL}${ruta}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...init?.headers },
    cache: "no-store",
  });
  if (!r.ok) {
    const cuerpo = await r.json().catch(() => null);
    const detalle = typeof cuerpo?.detail === "string" ? cuerpo.detail : `Error ${r.status}`;
    throw new Error(detalle);
  }
  return r.json() as Promise<T>;
}

export const listarHallazgos = () => pedir<Hallazgo[]>("/hallazgos");

export const aprobarHallazgo = (id: string) =>
  pedir<Hallazgo>(`/hallazgos/${encodeURIComponent(id)}/aprobar`, { method: "POST" });

export const descartarHallazgo = (id: string, motivo: string) =>
  pedir<Hallazgo>(`/hallazgos/${encodeURIComponent(id)}/descartar`, {
    method: "POST",
    body: JSON.stringify({ motivo }),
  });

export const redactarHallazgo = (id: string) =>
  pedir<Hallazgo>(`/hallazgos/${encodeURIComponent(id)}/redactar`, { method: "POST" });

export const proponerAlternativas = (id: string) =>
  pedir<Hallazgo>(`/hallazgos/${encodeURIComponent(id)}/alternativas`, { method: "POST" });

export const verificarAlternativa = (id: string, alternativa: Pick<Alternativa, "id" | "accion">) =>
  pedir<Verificacion>(`/hallazgos/${encodeURIComponent(id)}/verificar`, {
    method: "POST",
    body: JSON.stringify({ id: alternativa.id, accion: alternativa.accion, parametros: {} }),
  });
