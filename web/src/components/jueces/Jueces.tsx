"use client";

import { QrRol } from "@/components/jueces/QrRol";
import { Respaldo } from "@/components/jueces/Respaldo";
import { rolesWhatsapp } from "@/lib/api";
import { useSondeo } from "@/lib/useSondeo";

const CADA_MS = 10000;

export function Jueces() {
  const { datos, error } = useSondeo(rolesWhatsapp, CADA_MS);

  return (
    <div className="mx-auto w-full max-w-6xl flex-1 space-y-6 p-4 sm:p-6">
      <header>
        <h1 className="text-2xl font-semibold sm:text-3xl">Pruébalo con tu teléfono</h1>
        <p className="mt-1 text-lg text-tenue">
          Elige un rol, escanea su código y manda el mensaje que queda escrito. Desde ahí te llegan solo los cambios que te afectan.
        </p>
      </header>

      {error && (
        <p role="alert" className="rounded-xl bg-alerta/10 p-4 text-lg text-alerta">
          No se pudieron cargar los códigos: {error}. Usa los mensajes en vivo de abajo.
        </p>
      )}
      {datos && !datos.numero && (
        <p className="rounded-xl bg-white p-4 text-lg">WhatsApp no está conectado ahora. Usa los mensajes en vivo de abajo.</p>
      )}
      {datos?.numero && (
        <ul className="grid gap-4 sm:grid-cols-3">
          {datos.roles.map((r) => <QrRol key={r.rol} rol={r} />)}
        </ul>
      )}

      <Respaldo />

      <p className="text-sm text-tenue">
        Tu número se usa solo durante la demo y se borra al terminar. En pantalla se ven solo los últimos 4 dígitos.
      </p>
    </div>
  );
}
