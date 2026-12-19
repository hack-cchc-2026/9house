// Intermediario entre el navegador y la API de Compatibiliza.
// Agrega X-Api-Key desde el servidor: la llave nunca llega al navegador.
// Solo deja pasar las rutas que usa la web (no es un proxy abierto).
import type { NextRequest } from "next/server";

const API_URL = (process.env.API_URL ?? "http://localhost:8000").replace(/\/$/, "");
const API_KEY = process.env.API_KEY ?? "";

const PERMITIDAS: Record<string, RegExp[]> = {
  GET: [
    /^health$/, /^proyecto$/, /^hallazgos$/, /^eventos$/, /^precios$/,
    /^mensajes$/, /^whatsapp\/roles$/, /^bitacora$/, /^informe\.pdf$/, /^hallazgos\.bcf$/,
  ],
  POST: [
    /^hallazgos\/H-\d{3,}\/(aprobar|descartar|redactar|alternativas|verificar)$/,
    /^hallazgos\/redactar$/,
    // Modo de respaldo de la demo: un mensaje como si lo mandara un rol, sin teléfono
    /^whatsapp\/simular$/,
  ],
};

// Redactar y verificar esperan al modelo y al motor: más que el límite por defecto.
export const maxDuration = 60;

const ROLES_SIMULABLES = new Set(["arquitectura", "estructura", "clima"]);

function rolDe(cuerpo: string | undefined): string {
  try {
    const datos: unknown = JSON.parse(cuerpo ?? "");
    return typeof datos === "object" && datos !== null && "rol" in datos ? String(datos.rol) : "";
  } catch {
    return "";
  }
}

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

  const cuerpo = req.method === "POST" ? await req.text() : undefined;
  // El modo de respaldo escribe como especialista; nunca como coordinador, que
  // recibe el resumen del proyecto (los teléfonos simulados pasan esa verificación).
  if (camino === "whatsapp/simular" && !ROLES_SIMULABLES.has(rolDe(cuerpo))) {
    return Response.json({ detail: "Desde la web solo se escribe como arquitectura, estructura o clima" }, { status: 403 });
  }

  const destino = `${API_URL}/${camino}${req.nextUrl.search}`;
  const headers: HeadersInit = { "Content-Type": "application/json", ...(API_KEY && { "X-Api-Key": API_KEY }) };
  try {
    const r = await fetch(destino, {
      method: req.method,
      headers,
      body: cuerpo,
      cache: "no-store",
    });
    // En binario: el informe PDF y el BCF se corrompen si pasan como texto.
    const salida = new Headers({ "Content-Type": r.headers.get("Content-Type") ?? "application/json" });
    const descarga = r.headers.get("Content-Disposition");
    if (descarga) salida.set("Content-Disposition", descarga);
    return new Response(await r.arrayBuffer(), { status: r.status, headers: salida });
  } catch (e) {
    console.error("Proxy a la API falló", destino, e);
    return Response.json({ detail: "La API no responde" }, { status: 502 });
  }
}

export { reenviar as GET, reenviar as POST };
