import { SubNav } from "@/components/SubNav";

export default function AppLayout({ children }: { children: React.ReactNode }) {
  return (
    <>
      <div aria-hidden className="fondo-plano"><span /></div>
      <SubNav />
      {children}
    </>
  );
}
