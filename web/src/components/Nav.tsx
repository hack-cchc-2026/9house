import Link from "next/link";

// Cada enlace baja a su sección de la portada; desde /app vuelven a la portada.
const ENLACES = [
  { href: "/#como-funciona", texto: "Cómo funciona" },
  { href: "/#demo", texto: "Demo" },
  { href: "/#bitacora", texto: "Bitácora" },
  { href: "/#equipo", texto: "Equipo" },
];

export function Nav() {
  return (
    <header className="sticky top-0 z-10 border-b border-borde bg-fondo/90 backdrop-blur">
      <nav className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-6 gap-y-2 px-4 py-3">
        <Link href="/#" className="font-semibold tracking-tight">Compatibiliza</Link>
        <Link href="/app" className="ml-auto rounded-md bg-principal px-3 py-1.5 text-sm font-medium text-white hover:bg-principal-oscuro md:order-last">
          Abrir la demo
        </Link>
        <ul className="-mx-1 flex w-full gap-1 overflow-x-auto text-sm text-tenue md:w-auto md:gap-5">
          {ENLACES.map((e) => (
            <li key={e.href} className="shrink-0">
              <Link href={e.href} className="block rounded px-1 py-1 hover:text-tinta">{e.texto}</Link>
            </li>
          ))}
        </ul>
      </nav>
    </header>
  );
}
