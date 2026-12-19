import { SubNav } from "@/components/SubNav";

export default function AppLayout({ children }: { children: React.ReactNode }) {
  return (
    <>
      <SubNav />
      {children}
    </>
  );
}
