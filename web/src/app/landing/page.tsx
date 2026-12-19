import { redirect } from "next/navigation";

// La landing ahora es la portada; /landing queda por los enlaces que ya circularon.
export default function LandingAnterior() {
  redirect("/");
}
