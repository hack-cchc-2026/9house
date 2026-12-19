"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const VISTAS = [
  { href: "/app", texto: "Bandeja" },
  { href: "/app/bitacora", texto: "Bitácora" },
  { href: "/app/jueces", texto: "Jueces" },
];

export function SubNav() {
  const ruta = usePathname();
  return (
    <nav aria-label="Vistas de la app" className="border-b border-borde bg-papel">
      <ul className="mx-auto flex max-w-7xl gap-1 overflow-x-auto px-4 sm:px-6">
        {VISTAS.map((v) => {
          const activa = ruta === v.href;
          return (
            <li key={v.href} className="shrink-0">
              <Link href={v.href} aria-current={activa ? "page" : undefined}
                className={`block border-b-2 px-3 py-3 text-base font-medium focus-visible:outline-3 focus-visible:outline-principal
                  ${activa ? "border-tinta text-tinta" : "border-transparent text-tenue hover:text-tinta"}`}>
                {v.texto}
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
