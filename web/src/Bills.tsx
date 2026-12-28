import { useEffect, useRef, useState, type DragEvent } from "react";
import { api, ApiError, plural, rupees, type Bill, type BillLine } from "./api";
import { Camera, Next, Tick, Upload } from "./icons";
import { Failed, Head, Loading, Section } from "./ui";

type Sample = { name: string; bill: string; look: string; source: "patram" | "pretend"; in_stock: boolean };

/** Add a bill, and every bill ever added. */
export function Bills() {
  const [patram, setPatram] = useState<boolean | null>(null);
  const [bills, setBills] = useState<BillLine[] | null>(null);
  const [samples, setSamples] = useState<Sample[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [reading, setReading] = useState<{ sec: number; photo: string } | null>(null);
  const [over, setOver] = useState(false);
  const retry = useRef<(() => void) | null>(null);
  const load = () => Promise.all([api<{ patram: boolean }>("/status").then((s) => setPatram(s.patram)), api<BillLine[]>("/bills").then(setBills), api<Sample[]>("/samples").then(setSamples)])
    .catch((e: ApiError) => { setError(e.message); retry.current = () => { setError(null); void load(); }; });
  useEffect(() => { void load(); }, []);
  const busy = reading !== null;
  useEffect(() => {
    if (!busy) return;
    const t = setInterval(() => setReading((s) => s && { ...s, sec: s.sec + 1 }), 1000);
    return () => clearInterval(t);
  }, [busy]);

  async function add(photo: string, send: () => Promise<Bill>) {
    setError(null); setReading({ sec: 0, photo }); retry.current = () => void add(photo, send);
    try { location.hash = `/bill/${(await send()).id}`; }
    catch (e) {
      const x = e as ApiError; setError(x.message);
      if (!["offline", "read_failed", "server"].includes(x.code)) retry.current = null; // sending the same file again would not help
    }
    finally { setReading(null); }
  }
  const pick = (f?: File | null) => { if (f && !busy) void add(URL.createObjectURL(f), () => { const d = new FormData(); d.append("photo", f); return api<Bill>("/bills", "POST", d); }); };
  const latest = useRef(pick); latest.current = pick;
  useEffect(() => { const f = (e: ClipboardEvent) => { const x = [...(e.clipboardData?.files ?? [])].find((y) => y.type.startsWith("image/")); if (x) latest.current(x); }; addEventListener("paste", f); return () => removeEventListener("paste", f); }, []);
  const input = (camera: boolean) => (
    <input type="file" accept="image/jpeg,image/png" className="sr-only" {...(camera ? { capture: "environment" as const } : {})}
      onChange={(e) => { pick(e.target.files?.[0]); e.target.value = ""; }} />
  );
  const drag = { onDragOver: (e: DragEvent) => { e.preventDefault(); setOver(true); }, onDragLeave: () => setOver(false), onDrop: (e: DragEvent) => { e.preventDefault(); setOver(false); pick(e.dataTransfer.files[0]); } };
  const ring = "focus-within:outline-3 focus-within:outline-offset-2 focus-within:outline-green";
  if (patram === null && !error) return <Loading what="Opening bills" />;
  const drafts = bills?.filter((b) => b.status === "draft") ?? [], saved = bills?.filter((b) => b.status === "saved") ?? [];
  const fresh = samples.filter((s) => !s.in_stock), used = samples.filter((s) => s.in_stock), order = [...new Set(samples.map((s) => s.bill))];
  const tiles = (list: Sample[]) => <ul className="grid grid-cols-2 gap-3 sm:grid-cols-4 xl:grid-cols-6">{list.map((s) => (
    <li key={s.name}><button type="button" className="sheet w-full overflow-hidden text-left hover:border-ink/60" onClick={() => void add(`/api/samples/${s.name}/small`, () => api<Bill>(`/samples/${s.name}`, "POST"))}>
      <img src={`/api/samples/${s.name}/small`} alt="" loading="lazy" className="aspect-[4/3] w-full border-b border-line object-cover object-top" /><span className="block px-3 pt-2 font-medium">Sample {order.indexOf(s.bill) + 1}</span><span className="block px-3 pb-2 text-sm text-soft">{s.look}</span></button></li>))}</ul>;
  return (
    <>
      <Head title="Bills" sub="Photograph a purchase bill. Every row is read, checked, and added to stock once you agree." />
      {error && <div className="mb-5"><Failed message={error} retry={retry.current && !busy ? () => retry.current?.() : undefined} /></div>}
      {reading ? (
        <div role="status" className="sheet mb-8 grid items-center gap-6 p-5 sm:grid-cols-[14rem_1fr]">
          <div className="relative max-h-64 overflow-hidden rounded-lg border border-line bg-white"><img src={reading.photo} alt="The bill being read" className="w-full" /><span aria-hidden className="sweep absolute inset-y-0 left-0 w-1/4 bg-green/15" /></div>
          <div><p className="text-xl font-semibold">Reading the page</p><p className="mt-1 text-soft"><b className="font-semibold text-ink">{reading.sec} s</b> so far. A page can take a minute or more. Keep this screen open.</p></div>
        </div>
      ) : (
        <div {...drag} className={`mb-8 rounded-xl border-2 border-dashed p-4 transition-colors sm:p-6 ${over ? "border-green bg-wash" : "border-ink/25 bg-card"}`}>
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center">
            <label data-button className={`btn btn-main min-h-16 px-6 text-lg lg:hidden ${ring}`}><Camera size={24} />Take a photo{input(true)}</label>
            <label data-button className={`btn min-h-16 px-6 text-lg lg:border-green lg:bg-green lg:text-white lg:hover:bg-rail ${ring}`}><Upload size={24} />Choose a photo{input(false)}</label>
            <p className="text-soft"><span className="hidden lg:block lg:text-ink">{over ? "Drop it here" : "Or drop a photo here, or paste one."}</span>Lay the bill flat and keep the whole table in view.</p>
          </div>
        </div>
      )}
      {patram === false && !reading && samples.length > 0 && (
        <Section id="samples" title={fresh.length ? "Try it with a sample bill" : "Sample bills"} className="mb-9">
          <p className="-mt-1 mb-3 max-w-3xl text-soft">Patram is not connected here right now, so new photos cannot be read. {samples[0]?.source === "patram"
            ? <>These bills are synthetic, but <b className="font-semibold text-ink">Patram 1.5 really read them</b>. Its replies were saved and are used as they came, mistakes included.</>
            : <>These bills are synthetic and use <b className="font-semibold text-ink">pretend reads with planted mistakes</b>, so you can try every step.</>}</p>
          {fresh.length > 0 && tiles(fresh)}
          {used.length > 0 && <details className="mt-3"><summary className="min-h-11 w-fit py-2 text-soft hover:text-ink">Samples already in stock ({used.length})</summary><div className="mt-1">{tiles(used)}</div></details>}
        </Section>
      )}
      {drafts.length > 0 && <Section id="drafts" title="Waiting to be checked" className="mb-8"><List bills={drafts} /></Section>}
      <Section id="saved" title="In stock" right={saved.length > 0 && <span className="text-soft">{plural(saved.length, "bill")}</span>}>
        {!bills ? <p className="text-soft">Bills could not be loaded.</p> : saved.length === 0 ? <p className="sheet px-5 py-4 text-soft">No bills yet. The first one you save will show here.</p> : <List bills={saved} />}
      </Section>
    </>
  );
}

const List = ({ bills }: { bills: BillLine[] }) => (
  <ul className="sheet divide-y divide-rule overflow-hidden">{bills.map((b) => (
    <li key={b.id}><a href={`#/bill/${b.id}`} className="grid grid-cols-[4rem_1fr_auto] items-center gap-x-4 px-4 py-2.5 hover:bg-wash md:grid-cols-[4rem_2.2fr_1fr_1fr_1fr_9rem_auto]">
      <img src={b.small} alt="" loading="lazy" className="h-13 w-16 rounded border border-line object-cover object-top" />
      <span className="min-w-0"><span className="block font-medium">{b.distributor ?? "Distributor not read"}</span><span className="text-sm text-soft"><span className="md:hidden">{b.bill_no ?? "No number"}, {b.bill_date ?? "no date"}</span>{!!b.synthetic && <span className="hidden md:inline">{b.source === "pretend" ? "Synthetic, pretend read" : "Synthetic, read by Patram"}</span>}</span></span>
      <span className="hidden md:block"><span className="block">{b.bill_no ?? "Not read"}</span><span className="text-sm text-soft">Bill number</span></span>
      <span className="hidden md:block"><span className="block">{b.bill_date ?? "Not read"}</span><span className="text-sm text-soft">Bill date</span></span>
      <span className="hidden text-right md:block"><span className="block">{rupees(b.total) ?? "Not read"}</span><span className="text-sm text-soft">{plural(b.rows, "row")}</span></span>
      <span className="flex items-center justify-end gap-1.5 text-right font-medium">{b.status === "saved" ? <span className="flex items-center gap-1 text-green"><Tick size={18} />In stock</span> : b.open ? `${b.open} to check` : "Ready to save"}</span>
      <span className="hidden text-soft md:block"><Next size={18} /></span></a></li>))}</ul>
);
