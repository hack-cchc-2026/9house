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
