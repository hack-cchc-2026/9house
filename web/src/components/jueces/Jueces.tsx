"use client";

import { QrRol } from "@/components/jueces/QrRol";
import { Respaldo } from "@/components/jueces/Respaldo";
import { rolesWhatsapp } from "@/lib/api";
import { useSondeo } from "@/lib/useSondeo";
import { Pasos, type Paso } from "@/components/ui/Pasos";

const CADA_MS = 10000;

// Guía en pasos, como el Vertical Titled Stepper de ReUI en 21st.dev
// (https://21st.dev/@sean0205/components/c-stepper-15): en el teléfono va en columna.
const COMO_PROBAR: Paso[] = [
  { id: "rol", titulo: "Elige un rol", detalle: "Arquitecto, calculista o clima", estado: "guia" },
  { id: "qr", titulo: "Escanea su código", detalle: "Se abre WhatsApp con el mensaje escrito", estado: "guia" },
  { id: "enviar", titulo: "Envía el mensaje", detalle: "Quedas registrado en ese rol", estado: "guia" },
  { id: "recibir", titulo: "Recibe solo lo tuyo", detalle: "Te llegan los cambios que te afectan", estado: "guia" },
];

export function Jueces() {
  const { datos, error } = useSondeo(rolesWhatsapp, CADA_MS);

  return (
    <div className="mx-auto w-full max-w-6xl flex-1 space-y-6 p-4 sm:p-6">
      <header>
        <h1 className="text-2xl font-semibold sm:text-3xl">Pruébalo con tu teléfono</h1>
        <p className="mt-1 text-lg text-tenue">Desde tu WhatsApp, sin instalar nada.</p>
      </header>

      <div className="rounded-2xl bg-white/80 p-5 sm:p-6">
        <Pasos pasos={COMO_PROBAR} />
      </div>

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
