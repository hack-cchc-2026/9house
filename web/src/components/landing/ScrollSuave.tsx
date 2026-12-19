"use client";

import Lenis from "lenis";
import { useEffect } from "react";

// Scroll suave con Lenis solo en la landing; nada si la persona pidió menos movimiento.
export function ScrollSuave() {
  useEffect(() => {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const lenis = new Lenis({ autoRaf: true, anchors: true });
    return () => lenis.destroy();
  }, []);
  return null;
}
