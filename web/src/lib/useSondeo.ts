"use client";

import { useCallback, useEffect, useState } from "react";

// Pide `cargar` al entrar y cada `cadaMs` mientras la pestaña está visible:
// la bitácora y el modo de respaldo se ven moverse solos durante la demo.
export function useSondeo<T>(cargar: () => Promise<T>, cadaMs: number) {
  const [datos, setDatos] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);

  const recargar = useCallback(async () => {
    try {
      setDatos(await cargar());
      setError(null);
    } catch (e) {
      setError((e as Error).message);
    }
  }, [cargar]);

  useEffect(() => {
    let vigente = true;
    const tic = () => { if (vigente && document.visibilityState === "visible") void recargar(); };
    tic();
    const t = setInterval(tic, cadaMs);
    return () => { vigente = false; clearInterval(t); };
  }, [recargar, cadaMs]);

  return { datos, error, recargar };
}
