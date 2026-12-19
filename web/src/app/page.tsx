import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";

import { Aparece } from "@/components/landing/Aparece";
import { CIFRA_RESPALDO, CifraChoques } from "@/components/landing/CifraChoques";
import { DemoPortada } from "@/components/landing/DemoPortada";
import { QrDemo } from "@/components/landing/QrDemo";
import { ScrollSuave } from "@/components/landing/ScrollSuave";

export const metadata: Metadata = {
  title: "Compatibiliza: ningún cambio se pierde",
  description: "Cada cambio que llega por WhatsApp se compara con el modelo y avisa solo a quien le afecta.",
};

const URL_DEMO = "https://compatibiliza-web.vercel.app/app";

const PASOS = [
  { titulo: "Llega el cambio", texto: "Audio, texto o foto por WhatsApp. Se transcribe y queda guardado." },
  { titulo: "Se compara con el modelo", texto: "El motor revisa choques, holguras y alturas entre especialidades." },
  { titulo: "Avisa a los afectados", texto: "Solo a quien le toca, con la imagen del choque. Todo queda en la bitácora." },
];

const PREGUNTAS = [
  { p: "¿Quién es su dueño?", r: "El coordinador de proyecto o BIM." },
  { p: "¿Cuándo actúa?", r: "Al subir el proyecto y con cada cambio que llega." },
  { p: "¿Hasta dónde llega sola?", r: "Detecta, propone y redacta. No envía nada sin el coordinador; lo estructural va al calculista." },
  { p: "¿Cómo se corrige?", r: "Cada descarte con motivo se vuelve regla." },
  { p: "¿Qué necesita una empresa?", r: "Modelos por especialidad, la lista de especialistas y una tabla de precios." },
];

const BITACORA = [
  { hora: "10:41", texto: "El calculista pidió bajar la viga del eje C (audio guardado)." },
  { hora: "10:42", texto: "El coordinador aprobó la consulta a Clima." },
  { hora: "10:58", texto: "Clima respondió: desvía el ducto 25 cm." },
];

const EQUIPO = [
  { nombre: "Sebastián Vargas", rol: "Integración, datos y demo" },
  { nombre: "Danilo Naranjo", rol: "Motor de choques" },
  { nombre: "Paul Núñez", rol: "Agentes" },
  { nombre: "Gustavo Inostroza", rol: "Web y WhatsApp" },
];

const BOTON = "inline-flex min-h-14 items-center rounded-xl px-6 text-lg font-semibold focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-tinta";

export default function Inicio() {
  return (
    <main className="bg-papel text-lg">
      <ScrollSuave />

      <section className="mx-auto grid max-w-6xl items-center gap-10 px-5 pt-10 pb-20 sm:pt-16 lg:min-h-[calc(100svh-4rem)] lg:grid-cols-[1.1fr_1fr]">
        <div>
          <h1 className="text-[clamp(3rem,9vw,6.5rem)] leading-[0.92] font-extrabold tracking-[-0.04em] text-balance">
            Ningún cambio se pierde.
          </h1>
          <p className="mt-6 max-w-lg text-xl leading-relaxed sm:text-2xl">
            El calculista manda un audio. Compatibiliza lo compara con el modelo y avisa solo a quien le afecta.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Link href="/app" className={`${BOTON} bg-principal text-white hover:bg-principal-oscuro`}>Abrir la demo</Link>
            <a href="#como-funciona" className={`${BOTON} border-2 border-tinta hover:bg-white`}>Cómo funciona</a>
          </div>
        </div>
        <DemoPortada />
      </section>

      <section className="bg-hormigon">
        <div className="mx-auto max-w-6xl px-5 py-24 sm:py-32">
          <p className="text-[clamp(5rem,20vw,14rem)] leading-none font-extrabold tracking-[-0.05em] text-alerta tabular-nums">
            <Suspense fallback={CIFRA_RESPALDO}><CifraChoques /></Suspense>
          </p>
          <p className="mt-4 max-w-2xl text-2xl leading-snug font-semibold sm:text-3xl">
            choques entre arquitectura, estructura y clima en un solo edificio de oficinas, antes de poner el primer fierro.
          </p>
          <p className="mt-4 text-base text-tenue">Medido por nuestro motor en los modelos públicos BIM4LCA.</p>
        </div>
      </section>

      <section id="como-funciona" className="mx-auto max-w-6xl scroll-mt-20 px-5 py-24 sm:py-32">
        <h2 className="max-w-3xl text-4xl leading-tight font-extrabold tracking-tight sm:text-6xl">Tres pasos, sin abrir el modelo.</h2>
        <ol className="mt-12 grid gap-8 md:grid-cols-3">
          {PASOS.map((paso, i) => (
            <li key={paso.titulo}>
              <Aparece retrasoMs={i * 120} className="border-t-4 border-tinta pt-5">
                <span className="text-5xl font-extrabold text-principal tabular-nums">{i + 1}</span>
                <h3 className="mt-3 text-2xl font-bold">{paso.titulo}</h3>
                <p className="mt-2">{paso.texto}</p>
              </Aparece>
            </li>
          ))}
        </ol>
      </section>

      <section id="bitacora" className="mx-auto grid max-w-6xl scroll-mt-20 gap-10 px-5 py-24 sm:py-32 lg:grid-cols-[1fr_1.1fr]">
        <div>
          <h2 className="text-4xl leading-tight font-extrabold tracking-tight sm:text-6xl">Todo queda en la bitácora.</h2>
          <p className="mt-4 max-w-lg text-xl">Quién pidió el cambio, quién lo aprobó y a quién se avisó. Es tu respaldo para cobrar un adicional.</p>
        </div>
        <ol className="space-y-3" aria-label="Ejemplo de bitácora">
          {BITACORA.map((e) => (
            <li key={e.hora} className="grid grid-cols-[4rem_1fr] gap-4 rounded-xl border-2 border-borde bg-white p-4">
              <span className="font-bold tabular-nums">{e.hora}</span>
              <span>{e.texto}</span>
            </li>
          ))}
        </ol>
      </section>

      <section className="bg-tinta text-papel">
        <div className="mx-auto grid max-w-6xl gap-12 px-5 py-24 sm:py-32 lg:grid-cols-[1fr_1.2fr]">
          <h2 className="text-4xl leading-tight font-extrabold tracking-tight sm:text-6xl">
            La IA propone. El código verifica. La persona aprueba.
          </h2>
          <dl className="divide-y divide-white/20">
            {PREGUNTAS.map(({ p, r }) => (
              <div key={p} className="grid gap-1 py-4 sm:grid-cols-[13rem_1fr] sm:gap-6">
                <dt className="font-bold">{p}</dt>
                <dd className="text-papel/85">{r}</dd>
              </div>
            ))}
          </dl>
        </div>
      </section>

      <section id="demo" className="mx-auto grid max-w-6xl scroll-mt-20 items-center gap-10 px-5 py-24 sm:py-32 md:grid-cols-[1fr_auto]">
        <div>
          <h2 className="text-4xl leading-tight font-extrabold tracking-tight sm:text-6xl">Pruébalo desde tu teléfono.</h2>
          <p className="mt-4 max-w-lg text-xl">Escanea y decide tú: aprueba o descarta los choques reales de este edificio.</p>
          <Link href="/app" className={`${BOTON} mt-8 bg-principal text-white hover:bg-principal-oscuro`}>Abrir la demo</Link>
        </div>
        <QrDemo url={URL_DEMO} />
      </section>

      <section id="equipo" className="scroll-mt-20 border-t-2 border-borde bg-hormigon">
        <div className="mx-auto max-w-6xl px-5 py-20">
          <h2 className="text-4xl font-extrabold tracking-tight">Equipo 9House</h2>
          <p className="mt-2 text-tenue">Hack 2026 CChC, Santiago.</p>
          <ul className="mt-10 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
            {EQUIPO.map((p) => (
              <li key={p.nombre}>
                <p className="text-xl font-bold">{p.nombre}</p>
                <p className="text-tenue">{p.rol}</p>
              </li>
            ))}
          </ul>
          <p className="mt-16 text-sm text-tenue">
            Modelos BIM4LCA de Nordic Innovation, licencia CC BY-SA 4.0. Los precios de la demo son de ejemplo.
          </p>
        </div>
      </section>
    </main>
  );
}
