import Link from "next/link";

// Landing para los jurados (fase 4, ver CLAUDE.md §10). Por ahora, la portada.
export default function Home() {
  return (
    <main className="mx-auto flex w-full max-w-3xl flex-1 flex-col justify-center gap-6 px-4 py-24">
      <h1 className="text-4xl font-semibold tracking-tight sm:text-6xl">Ningún cambio se pierde.</h1>
      <p className="max-w-xl text-lg text-tenue">
        El coordinador de proyecto que no duerme: escucha cada cambio, lo compara con el modelo y avisa solo a quien le afecta.
      </p>
      <Link href="/app" className="w-fit rounded-md bg-principal px-4 py-2 font-medium text-white hover:bg-principal-oscuro">
        Abrir la demo
      </Link>
    </main>
  );
}
