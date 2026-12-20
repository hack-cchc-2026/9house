"use client";

import { useEffect, useRef, useState } from "react";

import type { AjusteAltura, Escena } from "@/components/visor/escena";
import { listarBitacora } from "@/lib/api";

type Estado = "esperando" | "cargando" | "listo" | "error";

// Visor 3D: muestra estructura y clima alrededor del choque elegido, con sus elementos en naranja.
// Los modelos (unos 30 MB) se piden recién cuando el visor aparece en pantalla.
export function Visor({ elementos, origenCambio }: { elementos: string[]; origenCambio?: string }) {
  const contenedor = useRef<HTMLDivElement>(null);
  const escena = useRef<Escena | null>(null);
  const [estado, setEstado] = useState<Estado>("esperando");
  const [encontrados, setEncontrados] = useState<number | null>(null);
  const ajuste = useAjuste(origenCambio);
  const clave = elementos.join(" ");

  useEffect(() => {
    const nodo = contenedor.current;
    if (!nodo) return;
    let vivo = true;
    const iniciar = async () => {
      setEstado("cargando");
      try {
        const { cargarModelos, Escena } = await import("@/components/visor/escena");
        const modelos = await cargarModelos();
        if (!vivo) return;
        escena.current = new Escena(nodo, modelos);
        setEstado("listo");
      } catch {
        if (vivo) setEstado("error");
      }
    };
    const observador = new IntersectionObserver(([entrada]) => {
      if (!entrada.isIntersecting) return;
      observador.disconnect();
      void iniciar();
    });
    observador.observe(nodo);
    return () => {
      vivo = false;
      observador.disconnect();
      escena.current?.destruir();
      escena.current = null;
    };
  }, []);

  useEffect(() => {
    if (estado !== "listo" || !escena.current) return;
    setEncontrados(escena.current.mostrar(clave ? clave.split(" ") : [], ajuste));
  }, [estado, clave, ajuste]);

  return (
    <div className="relative h-full min-h-[50vh] overflow-hidden rounded-2xl border border-borde bg-papel">
      <div ref={contenedor} className="absolute inset-0" />
      {estado !== "listo" && (
        <div className="absolute inset-0 grid place-items-center p-6 text-center text-tenue">
          <p className="text-lg">
            {estado === "error" ? "No se pudo cargar el modelo 3D. Recarga la página." : "Cargando el modelo 3D…"}
          </p>
        </div>
      )}
      {estado === "listo" && (
        <p className="pointer-events-none absolute top-3 left-3 rounded-lg bg-white/85 px-3 py-2 text-sm">
          {encontrados ? (
            <><span className="mr-1.5 inline-block size-2.5 rounded-full bg-alerta" aria-hidden />En naranja, lo que choca{ajuste ? `: la viga con su alto nuevo (${Math.round(ajuste.altura * 100)} cm)` : ""}</>
          ) : "Elige un choque para verlo en el modelo"}
          <span className="block text-tenue">Arrastra para girar, pellizca o usa la rueda para acercar</span>
        </p>
      )}
      {estado === "listo" && (
        <button
          type="button"
          onClick={() => escena.current?.reiniciar()}
          className="absolute right-3 bottom-3 min-h-12 rounded-xl border border-borde bg-white px-4 text-base font-medium text-principal shadow-sm hover:bg-papel focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-principal"
        >
          Volver al choque
        </button>
      )}
    </div>
  );
}

// Si el choque nació de un cambio de alto, la viga se dibuja con el valor nuevo de la bitácora.
function useAjuste(origenCambio?: string): AjusteAltura | undefined {
  const [ajuste, setAjuste] = useState<{ cambio: string; valor?: AjusteAltura }>();
  useEffect(() => {
    if (!origenCambio) return;
    let vivo = true;
    listarBitacora()
      .then((cambios) => {
        const c = cambios.find((x) => x.id === origenCambio);
        const valido = c && c.propiedad === "altura_m" && c.valor && c.elementos[0];
        if (vivo) setAjuste({ cambio: origenCambio, valor: valido ? { elemento: c.elementos[0], altura: c.valor! } : undefined });
      })
      .catch(() => vivo && setAjuste({ cambio: origenCambio }));
    return () => { vivo = false; };
  }, [origenCambio]);
  return origenCambio && ajuste?.cambio === origenCambio ? ajuste.valor : undefined;
}
