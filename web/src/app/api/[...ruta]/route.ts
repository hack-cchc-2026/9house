// Intermediario entre el navegador y la API de Compatibiliza.
// Agrega X-Api-Key desde el servidor: la llave nunca llega al navegador.
// Solo deja pasar las rutas que usa la web (no es un proxy abierto).
import type { NextRequest } from "next/server";

const API_URL = (process.env.API_URL ?? "http://localhost:8000").replace(/\/$/, "");
const API_KEY = process.env.API_KEY ?? "";

const PERMITIDAS: Record<string, RegExp[]> = {
  GET: [/^health$/, /^proyecto$/, /^hallazgos$/, /^eventos$/],
  POST: [/^hallazgos\/H-\d{3,}\/(aprobar|descartar)$/],
};

async function reenviar(req: NextRequest, ctx: RouteContext<"/api/[...ruta]">) {
  const { ruta } = await ctx.params;
  const camino = ruta.join("/");
  if (!PERMITIDAS[req.method]?.some((patron) => patron.test(camino))) {
    return Response.json({ detail: "Ruta no permitida" }, { status: 404 });
  }

  // Anti-CSRF: los POST solo desde la propia web y siempre como JSON.
  if (req.method === "POST") {
    const origen = req.headers.get("sec-fetch-site");
    if (origen && origen !== "same-origin" && origen !== "none") {
      return Response.json({ detail: "Origen no permitido" }, { status: 403 });
    }
    if (!req.headers.get("content-type")?.includes("application/json")) {
      return Response.json({ detail: "Se espera application/json" }, { status: 415 });
    }
  }

  const destino = `${API_URL}/${camino}${req.nextUrl.search}`;
  const headers: HeadersInit = { "Content-Type": "application/json", ...(API_KEY && { "X-Api-Key": API_KEY }) };
  try {
    const r = await fetch(destino, {
      method: req.method,
      headers,
      body: req.method === "POST" ? await req.text() : undefined,
      cache: "no-store",
    });
    return new Response(await r.text(), {
      status: r.status,
      headers: { "Content-Type": r.headers.get("Content-Type") ?? "application/json" },
    });
  } catch (e) {
    console.error("Proxy a la API falló", destino, e);
    return Response.json({ detail: "La API no responde" }, { status: 502 });
  }
}

export { reenviar as GET, reenviar as POST };
