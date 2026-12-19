// Corte constructivo de la portada: losa y viga de hormigón (achurado) y un ducto de
// clima que queda dentro de la viga cuando esta baja. El choque se pinta en naranja.
export function Corte() {
  return (
    <svg viewBox="0 0 360 200" role="img" aria-labelledby="corte-titulo" className="h-auto w-full">
      <title id="corte-titulo">Corte: la viga crece a 70 cm y choca con un ducto de clima</title>
      <defs>
        <pattern id="hormigon" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
          <line x1="0" y1="0" x2="0" y2="8" stroke="var(--color-tinta)" strokeWidth="1" opacity="0.35" />
        </pattern>
      </defs>
      {/* losa */}
      <rect x="0" y="16" width="360" height="26" fill="url(#hormigon)" stroke="var(--color-tinta)" strokeWidth="2" />
      {/* viga: arranca a 50 cm y baja a 70 cm */}
      <g className="corte-viga">
        <rect x="130" y="42" width="70" height="100" fill="url(#hormigon)" stroke="var(--color-tinta)" strokeWidth="2" />
        <rect x="130" y="42" width="70" height="100" fill="var(--color-papel)" opacity="0.55" />
      </g>
      {/* ducto de clima */}
      <rect x="20" y="118" width="320" height="36" rx="3" fill="var(--color-papel)" stroke="var(--color-principal)" strokeWidth="2.5" strokeDasharray="7 4" />
      {/* zona del choque */}
      <rect className="corte-choque" x="130" y="118" width="70" height="24" fill="var(--color-alerta)" />
      {/* cielo */}
      <line x1="0" y1="182" x2="360" y2="182" stroke="var(--color-tinta)" strokeWidth="1.5" strokeDasharray="2 5" />
      <text x="208" y="70" className="fill-tinta text-[13px] font-semibold">Viga eje 3, 70 cm</text>
      <text x="24" y="172" className="fill-principal text-[13px] font-semibold">Ducto de clima</text>
      <text x="290" y="196" className="fill-tenue text-[11px]">Cielo</text>
    </svg>
  );
}
