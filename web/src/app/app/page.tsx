import type { Metadata } from "next";

import { Bandeja } from "@/components/Bandeja";

export const metadata: Metadata = { title: "Bandeja · Compatibiliza" };

export default function AppPage() {
  return (
    <main className="mx-auto grid w-full max-w-6xl flex-1 gap-4 p-4 lg:grid-cols-[minmax(0,420px)_1fr]">
      <section aria-labelledby="titulo-bandeja" className="overflow-hidden rounded-lg border border-borde bg-white">
        <h1 id="titulo-bandeja" className="border-b border-borde px-4 py-3 font-semibold">Bandeja</h1>
        <Bandeja />
      </section>
      <section aria-label="Visor 3D"
        className="grid min-h-[50vh] place-items-center rounded-lg border border-dashed border-borde text-sm text-tenue">
        Visor 3D (Gustavo)
      </section>
    </main>
  );
}
