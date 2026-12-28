import { useEffect, useRef, useState } from "react";
import { api, ApiError, listMonth, month, notListed, type Found } from "./api";
import { Close, Search } from "./icons";
import { Batch } from "./ui";

/** Find any medicine or batch from any screen. Also answers "is this number on the failed list?" for a batch that was never in stock. */
export function Find() {
  const [q, setQ] = useState("");
  const [r, setR] = useState<(Found & { q: string }) | null>(null);
  const [open, setOpen] = useState(false);
  const [at, setAt] = useState(-1);
  const [error, setError] = useState<string | null>(null);
  const input = useRef<HTMLInputElement>(null), box = useRef<HTMLDivElement>(null), latest = useRef(0);
  useEffect(() => {
    const key = (e: KeyboardEvent) => { if (e.key === "/" && !e.metaKey && !e.ctrlKey && !(e.target as HTMLElement).closest("input, textarea, select")) { e.preventDefault(); input.current?.focus(); } };
    const away = (e: PointerEvent) => { if (!box.current?.contains(e.target as Node)) setOpen(false); };
    addEventListener("keydown", key); addEventListener("pointerdown", away); return () => { removeEventListener("keydown", key); removeEventListener("pointerdown", away); };
  }, []);
  useEffect(() => {
    const n = ++latest.current; setAt(-1);
    if (!q.trim()) { setR(null); setError(null); return; }
    const t = setTimeout(() => api<Found>(`/find?${new URLSearchParams({ q })}`).then((x) => { if (n === latest.current) { setR({ ...x, q }); setError(null); } }).catch((e: ApiError) => { if (n === latest.current) setError(e.message); }), 130);
    return () => clearTimeout(t);
  }, [q]);
  const go = (id: number) => { location.hash = `/lot/${id}`; setOpen(false); setQ(""); input.current?.blur(); };
  const show = open && q.trim() !== "" && (r !== null || error !== null), lots = r?.lots ?? [];
  return (
    <div ref={box} className="relative w-full max-w-xl">
      <span className="pointer-events-none absolute top-1/2 left-3.5 -translate-y-1/2 text-soft"><Search size={20} /></span>
      <input ref={input} type="search" role="combobox" aria-expanded={show} aria-controls="found" aria-activedescendant={at >= 0 ? `found-${at}` : undefined} aria-label="Find a medicine or batch number" placeholder="Medicine or batch" autoComplete="off" spellCheck={false}
        className="field border-line pr-11 pl-11 placeholder:text-soft" value={q} onFocus={() => setOpen(true)} onChange={(e) => { setQ(e.target.value); setOpen(true); }}
        onKeyDown={(e) => {
          if (e.key === "Escape") { setOpen(false); setQ(""); input.current?.blur(); }
          else if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); setAt((x) => Math.max(-1, Math.min(lots.length - 1, x + (e.key === "ArrowDown" ? 1 : -1)))); }
          else if (e.key === "Enter" && r?.q === q) { const l = lots[at] ?? (lots.length === 1 ? lots[0] : undefined); if (l) go(l.id); }
        }} />
      {q ? <button type="button" aria-label="Clear" className="absolute top-0 right-0 grid size-12 place-items-center text-soft hover:text-ink" onClick={() => { setQ(""); input.current?.focus(); }}><Close size={18} /></button>
        : <kbd aria-hidden className="pointer-events-none absolute top-1/2 right-3 hidden -translate-y-1/2 rounded border border-line px-1.5 font-mono text-xs leading-5 text-soft lg:block">/</kbd>}
      {show && (
        <div id="found" className="sheet absolute inset-x-0 top-full z-40 mt-2 max-h-[70vh] overflow-auto shadow-[0_12px_32px_-12px_rgb(20_24_26/0.35)]">
          {error ? <p className="p-4">{error}</p> : <>
            {lots.length > 0 && <ul role="listbox" aria-label="In your stock" className="py-1.5">{lots.map((l, i) => (
              <li key={l.id} id={`found-${i}`} role="option" aria-selected={i === at} onPointerMove={() => setAt(i)} onClick={() => go(l.id)} className={`grid min-h-14 cursor-pointer grid-cols-[1fr_auto] items-center gap-x-4 px-4 py-1.5 ${i === at ? "bg-wash" : ""}`}>
                <span className="min-w-0"><span className="block font-medium">{l.product}</span><span className="text-sm text-soft"><Batch className="text-ink">{l.batch}</Batch><span className="ml-3">{month(l.expiry)}</span></span></span>
                <span className="text-right text-sm">{l.state === "held" ? <b className="font-semibold text-stop">On hold</b> : l.state === "look" ? <b className="font-semibold">Look at the pack</b> : null}<span className="block"><b className="text-base font-semibold">{l.left}</b> <span className="text-soft">in store</span></span></span>
              </li>))}</ul>}
            {r!.more > 0 && <a className="link block border-t border-rule px-4 py-3" href="#/stock" onClick={() => { sessionStorage.setItem("stock", q); dispatchEvent(new Event("stock-search")); setOpen(false); setQ(""); }}>{r!.more} more in Stock</a>}
            {r!.listed.length > 0 && <div className="border-t border-line bg-stopwash px-4 py-3"><p className="text-sm font-semibold text-stop">On the failed list</p>
              <ul>{r!.listed.map((x) => <li key={x.batch + x.product} className="py-1.5 text-sm"><span className="batch text-base font-semibold">{x.batch}</span><span className="ml-3">{x.product}{x.maker && `, ${x.maker}`}</span><span className="block text-soft">{listMonth(x.month)}. {x.reason}</span></li>)}</ul></div>}
            {!lots.length && <p className="border-t border-rule px-4 py-3 first:border-0">{r!.listed.length ? "Never in your stock." : r!.batch_like ? <>Never in your stock. {notListed(r!.list)}.</> : "No medicine or batch matches."}</p>}
          </>}
        </div>
      )}
    </div>
  );
}
