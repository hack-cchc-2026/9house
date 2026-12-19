import type { Metadata } from "next";

import { Bandeja } from "@/components/Bandeja";

export const metadata: Metadata = { title: "Bandeja · Compatibiliza" };

export default function AppPage() {
  return (
    <main className="flex flex-1 flex-col">
      <h1 className="sr-only">Bandeja del coordinador</h1>
      <Bandeja />
    </main>
  );
}
