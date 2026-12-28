import { useEffect, useState } from "react";
import { api, ApiError, listMonth, month, type Label as L } from "./api";
import { Back, Print } from "./icons";
import { Failed, Loading } from "./ui";

const LOCAL = /^(localhost|127\.|\[::1\]|0\.0\.0\.0)/;
/** Labels for a shelf, or a large one for a held batch. The code opens this batch's trail, so what a person sees is always today's answer, never what was true when it was printed. */
export function Label({ id }: { id: number }) {
  const [d, setD] = useState<L | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [n, setN] = useState("1");
  const load = () => { setError(null); api<L>(`/lots/${id}/label?at=${encodeURIComponent(location.origin)}`).then(setD).catch((e: ApiError) => setError(e.message)); };
  useEffect(load, [id]);
  if (!d) return error ? <Failed message={error} retry={load} /> : <Loading what="Making the label" />;
  const l = d.lot, held = l.state === "held", many = Math.min(60, Math.max(1, Number(n) || 1));
  return (
    <div>
      <header className="mb-6 print:hidden"><div className="flex items-start gap-3"><a href={`#/lot/${id}`} aria-label="Back to the batch" className="btn size-12 shrink-0 px-0"><Back /></a><div><h1 className="text-2xl font-semibold">{held ? "Hold label" : "Shelf label"}</h1><p className="text-soft">Scanning it opens this batch as it is on that day.</p></div></div>
        <div className="mt-5 flex flex-wrap items-end gap-3"><label><span className="mb-1 block text-sm font-medium">How many</span><input className="field w-24 text-right" inputMode="numeric" maxLength={2} value={n} onChange={(e) => setN(e.target.value.replace(/\D/g, ""))} /></label><button type="button" className="btn btn-main" onClick={() => window.print()}><Print size={20} />Print {many === 1 ? "label" : `${many} labels`}</button><p className="pb-3 text-sm text-soft">{held ? "90 × 60 mm" : "59 × 33 mm"}, on plain A4 or sticker sheets</p></div>
        {LOCAL.test(location.host) && <p className="note mt-4">This app is open as <b className="font-semibold">{location.host}</b>, which only works on this computer. A phone's own camera could not open this label. The Scan button in this app can. To use other phones, open the app at its network or web address and print from there.</p>}
      </header>
      <ul className="flex flex-wrap gap-[4mm] print:gap-[3mm]">{Array.from({ length: many }, (_, i) => (
        <li key={i} className={`flex break-inside-avoid flex-col overflow-hidden bg-white text-black ${held ? "h-[60mm] w-[90mm] border-[0.8mm] border-black" : "h-[33mm] w-[59mm] rounded-[1.5mm] border border-black/50"}`}>
          {held && <p className="bg-black py-[1.5mm] text-center text-[7mm] leading-none font-bold text-white [print-color-adjust:exact]">ON HOLD. DO NOT ISSUE</p>}
          <div className="flex min-h-0 flex-1 items-center gap-[1mm] pr-[2.5mm]"><span role="img" aria-label={`QR code for batch ${l.batch}`} className={`shrink-0 [&_svg]:block [&_svg]:h-full [&_svg]:w-full ${held ? "size-[42mm]" : "size-[28mm]"}`} dangerouslySetInnerHTML={{ __html: d.svg }} />
            <div className="min-w-0 flex-1"><p className={`line-clamp-3 font-semibold ${held ? "text-[4.4mm] leading-[5mm]" : "text-[3.2mm] leading-[3.7mm]"}`}>{l.product}</p>
              <p className={`mt-[1mm] font-mono font-semibold break-all ${held ? "text-[5.4mm] leading-[6mm]" : "text-[4mm] leading-[4.500mm]"}`}>{l.batch || "No batch no."}</p><p className={`mt-[0.8mm] ${held ? "text-[3.8mm]" : "text-[3mm]"} leading-tight`}>Exp {month(l.expiry)}</p>
              {held && l.match && <p className="mt-[1mm] text-[3.2mm] leading-tight">CDSCO failed list, {listMonth(l.match.month)}</p>}{d.practice && <p className={`mt-[0.8mm] font-semibold ${held ? "text-[3mm]" : "text-[2.4mm]"} leading-tight`}>PRACTICE, NOT REAL</p>}</div></div>
        </li>))}</ul>
    </div>
  );
}
