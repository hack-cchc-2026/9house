"use client";

import QRCode from "qrcode";
import { useEffect, useState } from "react";

import type { RolWhatsapp } from "@/lib/api";

export function QrRol({ rol }: { rol: RolWhatsapp }) {
  const [svg, setSvg] = useState<string | null>(null);

  // El SVG lo genera la librería a partir de nuestro propio enlace wa.me (no hay texto de usuario)
  useEffect(() => {
    let vigente = true;
    QRCode.toString(rol.enlace, { type: "svg", margin: 1, errorCorrectionLevel: "M",
      color: { dark: "#16212b", light: "#ffffff" } })
      .then((s) => { if (vigente) setSvg(s); })
      .catch(() => { if (vigente) setSvg(null); });
    return () => { vigente = false; };
  }, [rol.enlace]);

  const registrados = rol.registrados === 0
    ? "Nadie registrado aún"
    : `${rol.registrados} registrado${rol.registrados > 1 ? "s" : ""}`;

  return (
    <li className="flex flex-col items-center rounded-2xl bg-white p-5 text-center">
      <h3 className="text-xl font-semibold">{rol.nombre}</h3>
      <a href={rol.enlace} target="_blank" rel="noopener noreferrer"
        className="mt-3 block size-44 rounded-xl border-2 border-borde p-2 focus-visible:outline-3 focus-visible:outline-principal sm:size-52 [&_svg]:size-full"
        aria-label={`Abrir WhatsApp como ${rol.nombre.toLowerCase()}`}>
        {svg && <span className="block size-full" dangerouslySetInnerHTML={{ __html: svg }} />}
      </a>
      <p className="mt-3 text-base text-tenue">Escanea y envía «{rol.texto}»</p>
      <p className="mt-1 text-sm text-tenue tabular-nums">{registrados}</p>
    </li>
  );
}
