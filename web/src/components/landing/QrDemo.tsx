import QRCode from "qrcode";

// QR generado en el servidor como SVG: el navegador no descarga ninguna librería.
export async function QrDemo({ url }: { url: string }) {
  const svg = await QRCode.toString(url, {
    type: "svg",
    margin: 1,
    errorCorrectionLevel: "M",
    color: { dark: "#16212b", light: "#ffffff" },
  });
  return (
    <div role="img" aria-label={`Código QR que abre ${url}`}
      className="size-48 rounded-2xl border-2 border-borde bg-white p-3 sm:size-56 [&_svg]:size-full"
      dangerouslySetInnerHTML={{ __html: svg }} />
  );
}
