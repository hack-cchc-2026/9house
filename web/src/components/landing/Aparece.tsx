"use client";

import { useEffect, useRef, useState, type ReactNode } from "react";

// Muestra su contenido cuando entra en pantalla (una vez). El estilo vive en globals.css
// (.aparece) y respeta prefers-reduced-motion.
export function Aparece({ children, retrasoMs = 0, className = "" }: {
  children: ReactNode;
  retrasoMs?: number;
  className?: string;
}) {
  const ref = useRef<HTMLDivElement>(null);
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    const nodo = ref.current;
    if (!nodo) return;
    const observador = new IntersectionObserver(([entrada]) => {
      if (entrada.isIntersecting) {
        setVisible(true);
        observador.disconnect();
      }
    }, { threshold: 0.3 });
    observador.observe(nodo);
    return () => observador.disconnect();
  }, []);

  return (
    <div ref={ref} data-visible={visible} style={{ transitionDelay: `${retrasoMs}ms` }} className={`aparece ${className}`}>
      {children}
    </div>
  );
}
