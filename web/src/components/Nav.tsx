import Link from "next/link";

const ENLACES = [
  { href: "/landing#como-funciona", texto: "Cómo funciona" },
  { href: "/landing#demo", texto: "Demo" },
  { href: "/app#bitacora", texto: "Bitácora" },
  { href: "/landing#equipo", texto: "Equipo" },
];

export function Nav() {
  return (
    <header className="sticky top-0 z-10 border-b border-borde bg-fondo/90 backdrop-blur">
      <nav className="mx-auto flex max-w-6xl items-center gap-6 px-4 py-3">
        <Link href="/landing" className="font-semibold tracking-tight">Compatibiliza</Link>
        <ul className="hidden gap-5 text-sm text-tenue md:flex">
          {ENLACES.map((e) => (
            <li key={e.href}>
              <Link href={e.href} className="hover:text-tinta">{e.texto}</Link>
            </li>
          ))}
        </ul>
        <Link href="/app" className="ml-auto rounded-md bg-principal px-3 py-1.5 text-sm font-medium text-white hover:bg-principal-oscuro">
          Abrir la demo
        </Link>
      </nav>
    </header>
  );
}
