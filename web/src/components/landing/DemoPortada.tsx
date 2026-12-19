import { Corte } from "@/components/landing/Corte";

// La portada muestra el producto: llega el audio, aparece el choque, se avisa a clima.
// Es una sola secuencia al cargar; con movimiento reducido se ve el estado final.
export function DemoPortada() {
  return (
    <div className="space-y-3" aria-label="Ejemplo: un audio del calculista genera un aviso a clima">
      <div className="paso-portada max-w-sm rounded-2xl rounded-tl-sm border-2 border-borde bg-white p-4 [--retraso:200ms]">
        <p className="text-sm font-semibold text-tenue">Calculista, por WhatsApp</p>
        <div className="mt-2 flex items-center gap-3" aria-hidden>
          <span className="grid size-9 place-items-center rounded-full bg-tinta text-white">
            <svg viewBox="0 0 12 12" className="size-3 fill-current"><path d="M3 1.5v9l7-4.5z" /></svg>
          </span>
          <span className="flex h-6 flex-1 items-center gap-[3px]">
            {[6, 14, 10, 20, 8, 16, 22, 12, 6, 18, 10, 14, 8, 20, 12, 6].map((h, i) => (
              <span key={i} className="w-[3px] rounded-full bg-tinta/70" style={{ height: h }} />
            ))}
          </span>
          <span className="text-sm tabular-nums text-tenue">0:09</span>
        </div>
        <p className="mt-3 text-lg leading-snug">“La viga del eje 3 entre D y E del piso 3 la subimos a 70&nbsp;cm.”</p>
      </div>

      <div className="paso-portada rounded-2xl border-2 border-alerta bg-white p-4 [--retraso:1300ms]">
        <Corte />
        <p className="mt-2 text-xl font-semibold">Ahora choca con 4 ductos de clima</p>
      </div>

      <div className="paso-portada ml-auto max-w-sm rounded-2xl rounded-tr-sm bg-principal p-4 text-white [--retraso:2600ms]">
        <p className="text-lg font-semibold">Clima recibió la consulta</p>
        <p className="text-base text-white/85">Con la imagen del choque. Quedó en la bitácora.</p>
      </div>
    </div>
  );
}
