import type { Metadata } from "next";

import { Jueces } from "@/components/jueces/Jueces";

export const metadata: Metadata = { title: "Jueces · Compatibiliza" };

export default function JuecesPage() {
  return (
    <main className="flex flex-1 flex-col">
      <Jueces />
    </main>
  );
}
