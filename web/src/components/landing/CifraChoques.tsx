import { cacheLife } from "next/cache";

// Cifra real del motor, leída de la API y guardada unos minutos. Si la API no responde,
// queda la última medición conocida.
const ULTIMA_MEDICION = 1077;

async function contarHallazgos(): Promise<number> {
  "use cache";
  cacheLife("minutes");
  const base = process.env.API_URL;
  if (!base) return ULTIMA_MEDICION;
  try {
    const respuesta = await fetch(`${base}/hallazgos`, { signal: AbortSignal.timeout(5000) });
    if (!respuesta.ok) return ULTIMA_MEDICION;
    const lista: unknown = await respuesta.json();
    return Array.isArray(lista) && lista.length > 0 ? lista.length : ULTIMA_MEDICION;
  } catch (error) {
    console.error("No se pudo leer la cantidad de hallazgos:", error);
    return ULTIMA_MEDICION;
  }
}

export const formatearCifra = (n: number) => n.toLocaleString("es-CL");

export async function CifraChoques() {
  return <>{formatearCifra(await contarHallazgos())}</>;
}

export const CIFRA_RESPALDO = formatearCifra(ULTIMA_MEDICION);
