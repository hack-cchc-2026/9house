// Panel del visor 3D (Gustavo). Recibe los GlobalId del hallazgo elegido para resaltarlos.
export function Visor({ elementos }: { elementos: string[] }) {
  return (
    <div className="grid h-full min-h-[50vh] place-items-center rounded-2xl border-2 border-dashed border-borde p-6 text-center text-tenue">
      <div>
        <p className="text-lg">Visor 3D</p>
        <p className="mt-1 text-sm">{elementos.length} elementos para resaltar</p>
      </div>
    </div>
  );
}
