import { useEffect, useLayoutEffect, useRef, useState, type ReactNode } from "react";
import { Close, Download } from "./icons";
import { listMonth, type ListInfo, type Lot, notListed, type Outline } from "./api";

/** The top of every screen. */
export const Head = ({ title, id, sub, children }: { title: ReactNode; id?: string; sub?: ReactNode; children?: ReactNode }) => (
  <header className="mb-6 flex flex-wrap items-end justify-between gap-x-8 gap-y-3"><div className="min-w-0"><h1 id={id} className="text-2xl font-semibold tracking-[-0.01em] md:text-3xl">{title}</h1>{sub && <p className="mt-1.5 text-soft">{sub}</p>}</div>{children}</header>
);
export const Section = ({ title, id, right, children, className = "" }: { title: ReactNode; id: string; right?: ReactNode; children: ReactNode; className?: string }) => (
  <section aria-labelledby={id} className={className}><div className="mb-2 flex min-h-9 items-end justify-between gap-4"><h2 id={id} className="text-lg font-semibold">{title}</h2>{right}</div>{children}</section>
);
export const Loading = ({ what }: { what: string }) => <div role="status" className="space-y-3 pt-1"><span className="sr-only">{what}</span><div className="h-9 w-64 rounded-lg bg-line/60" /><div className="h-5 w-96 max-w-full rounded bg-line/40" /><div className="mt-6 h-64 rounded-xl border border-line bg-card" /></div>;
export const Empty = ({ title, children }: { title: string; children?: ReactNode }) => <div className="sheet px-6 py-10"><p className="text-lg font-semibold">{title}</p><div className="mt-1 max-w-prose text-soft">{children}</div></div>;
export const Failed = ({ message, retry }: { message: string; retry?: () => void }) => (
  <div role="alert" className="note"><p>{message}</p>{retry && <button type="button" className="link min-h-11" onClick={retry}>Try again</button>}</div>
);
export const Batch = ({ children, className = "" }: { children: string; className?: string }) => children ? <span className={`batch ${className}`}>{children}</span> : <span className="text-soft">No batch number</span>;

/** Each character of a, and whether it has no partner in b. Handles a character that was left out or added. */
function odd(a: string, b: string): [string, boolean][] {
  const best = Array.from({ length: a.length + 1 }, () => new Array<number>(b.length + 1).fill(0)), out: [string, boolean][] = [];
  for (let i = a.length - 1; i >= 0; i--) for (let j = b.length - 1; j >= 0; j--) best[i]![j] = a[i] === b[j] ? best[i + 1]![j + 1]! + 1 : Math.max(best[i + 1]![j]!, best[i]![j + 1]!);
  for (let i = 0, j = 0; i < a.length; ) {
    if (j < b.length && a[i] === b[j]) { out.push([a[i++]!, false]); j++; }
    else if (j < b.length && best[i]![j + 1]! >= best[i + 1]![j]!) j++;
    else out.push([a[i++]!, true]);
  }
  return out;
}

/** Two batch numbers, one above the other, with the characters that differ marked. */
export function Compare({ read, listed, label = "Failed batch", tone = "text-stop" }: { read: string; listed: string; label?: string; tone?: string }) {
  const line = (a: string, b: string, cls = "") => <span className={`font-mono text-2xl tracking-[0.12em] ${cls}`}>{odd(a, b).map(([c, off], i) => <span key={i} className={off ? "border-b-3 border-current font-semibold" : ""}>{c}</span>)}</span>;
  return <dl className="mb-4 grid w-fit grid-cols-[auto_1fr] items-baseline gap-x-6 gap-y-1 text-sm text-soft"><dt>Read as</dt><dd className="text-ink">{line(read, listed)}</dd><dt>{label}</dt><dd>{line(listed, read, tone)}</dd></dl>;
}

/** What the failed list says about a batch. Red is only ever used for a failed batch. */
export function ListStatus({ lot, list }: { lot: Lot; list: ListInfo }) {
  if (lot.state === "held") return <span className="font-semibold text-stop">On hold{lot.match ? `, listed ${listMonth(lot.match.month)}` : ""}</span>;
  if (lot.state === "look") return <span className="font-semibold">Close to failed batch <span className="batch">{lot.match?.failed_batch}</span></span>;
  if (lot.cleared) return <span>This number is on the list ({listMonth(lot.cleared)}). Marked as a different batch</span>;
  return <span className="text-soft">{lot.batch ? notListed(list) : "Cannot be checked without a batch number"}</span>;
}

/** The same rows as a file. Excel keeps batch numbers exactly as printed. */
export const Files = ({ path, query = "" }: { path: string; query?: string }) => (
  <div className="flex items-center gap-1"><a className="btn" href={`/api/export/${path}.xlsx${query && "?" + query}`} download><Download size={20} />Excel</a><a className="link inline-flex min-h-12 items-center px-3" href={`/api/export/${path}.csv${query && "?" + query}`} download>CSV</a></div>
);

/** A panel over the page. Escape, the cross and a tap outside all close it. */
export function Over({ title, onClose, children }: { title: string; onClose: () => void; children: ReactNode }) {
  const box = useRef<HTMLDialogElement>(null);
  useEffect(() => { const b = box.current; if (b && !b.open) b.showModal(); return () => b?.close(); }, []);
  return (
    <dialog ref={box} aria-label={title} onCancel={(e) => { e.preventDefault(); onClose(); }} onClick={(e) => { if (e.target === box.current) onClose(); }}
      className="m-auto max-h-[94dvh] w-[min(40rem,calc(100vw-1.5rem))] overflow-auto rounded-xl border border-line bg-card p-0 text-ink backdrop:bg-ink/55">
      <div className="p-4 sm:p-6"><div className="mb-3 flex items-center justify-between gap-4"><h2 className="text-xl font-semibold">{title}</h2><button type="button" aria-label="Close" className="btn size-11 min-h-0 shrink-0 px-0" onClick={onClose}><Close size={20} /></button></div>{children}</div>
    </dialog>
  );
}

/** A question before a step that cannot be taken back. Closing it any way other than the first button means no. */
export type Ask = { title: string; text: string; yes: string; act: () => unknown };
export function Sure({ ask, onClose }: { ask: Ask | null; onClose: () => void }) {
  if (!ask) return null;
  return <Over title={ask.title} onClose={onClose}><p className="text-soft">{ask.text}</p>
    <div className="mt-5 flex flex-wrap gap-2"><button type="button" className="btn btn-main" onClick={() => { onClose(); void ask.act(); }}>{ask.yes}</button><button type="button" className="btn" onClick={onClose}>Cancel</button></div></Over>;
}

/** Where a batch is now, as one bar split by quantity. The same idea as the trail, one line high. */
export function Split({ at, left, held, sent = 0 }: { at: { id: number; name: string; qty: number }[]; left: number; held: boolean; sent?: number }) {
  const parts = [...at.map((p) => ({ key: String(p.id), name: p.name, qty: p.qty, store: false })), ...(left ? [{ key: "store", name: "Store", qty: left, store: true }] : [])];
  if (!parts.length) return <p className="text-soft">{sent ? `${sent} sent back to the distributor` : "None left anywhere"}</p>;
  const tone = (s: boolean) => held ? (s ? "bg-[#e3b0ab]" : "bg-stop") : s ? "bg-[#b4cfc0]" : "bg-green";
  return (
    <div><div aria-hidden className="flex h-2.5 gap-0.5 overflow-hidden rounded-sm">{parts.map((p) => <span key={p.key} className={`min-w-1 ${tone(p.store)}`} style={{ flexGrow: p.qty, flexBasis: 0 }} />)}</div>
      <p className="mt-1.5 flex flex-wrap gap-x-4 text-sm">{parts.map((p) => <span key={p.key} className={p.store ? "text-soft" : ""}><b className="font-semibold text-ink">{p.qty}</b> {p.name}</span>)}</p></div>
  );
}

/** A strip cut from the bill photo: the line on the paper itself. box is [left, top, right, bottom] as fractions of the page.
 *  On a phone the strip is wider than the screen. from says how far along it starts, because most bills print the name first and the prices last. */
export function Paper({ src, outline, box, label, wide = 760, from = 0 }: { from?: number; src: string; outline?: Outline; box?: [number, number, number, number]; label: string; wide?: number }) {
  const [size, setSize] = useState<[number, number] | null>(null);
  const [bad, setBad] = useState(false);
  const roll = useRef<HTMLDivElement>(null);
  useLayoutEffect(() => { const r = roll.current; if (r && size) r.scrollLeft = (r.scrollWidth - r.clientWidth) * from; }, [from, size]);
  let b = box;
  if (outline) { const y = outline.map((p) => p[1]), t = Math.min(...y), e = Math.max(...y), pad = (e - t) * 0.42; b = [0.02, Math.max(0, t - pad), 0.98, Math.min(1, e + pad)]; }
  if (!b) return null;
  const [x0, y0, x1, y1] = b, w = x1 - x0, h = y1 - y0, pts = outline?.map(([x, y]) => `${((x - x0) / w) * 100},${((y - y0) / h) * 100}`);
  if (bad) return <p className="p-3 text-sm">The photo could not be loaded. The values are still here.</p>;
  return (
    <div ref={roll} tabIndex={0} role="group" aria-label={`${label}. Scroll sideways to see all of it`} className="overflow-x-auto rounded-lg border border-line bg-white">
      <div className="relative overflow-hidden" style={{ minWidth: wide, aspectRatio: size ? `${w * size[0]} / ${h * size[1]}` : "22 / 1" }}>
        <img src={src} alt={label} onLoad={(e) => setSize([e.currentTarget.naturalWidth, e.currentTarget.naturalHeight])} onError={() => setBad(true)} className="absolute max-w-none" style={{ width: `${100 / w}%`, left: `${(-x0 / w) * 100}%`, top: `${(-y0 / h) * 100}%` }} />
        {pts && <svg aria-hidden viewBox="0 0 100 100" preserveAspectRatio="none" className="absolute inset-0 h-full w-full"><path d={`M0,0H100V100H0Z M${pts.join("L")}Z`} fillRule="evenodd" fill="#f5f4ee" fillOpacity="0.72" /></svg>}
      </div>
    </div>
  );
}
