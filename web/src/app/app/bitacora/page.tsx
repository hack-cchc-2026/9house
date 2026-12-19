import type { Metadata } from "next";

import { Bitacora } from "@/components/Bitacora";

export const metadata: Metadata = { title: "Bitácora · Compatibiliza" };

export default function BitacoraPage() {
  return (
    <main className="flex flex-1 flex-col">
      <Bitacora />
    </main>
  );
}
