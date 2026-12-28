import { useEffect, useRef, useState, type FormEvent } from "react";
import { ago, api, ApiError, month, requestDone, requestId, timeLeft, type Lot, type StockResult, type Trail } from "./api";
import { Search } from "./icons";
import { Batch, Failed, Head, Section } from "./ui";

type Recent = { id: number; kind: "issue" | "return"; qty: number; created_at: string; place: string; lot_id: number; product: string; batch: string };
type Places = { places: { id: number; name: string }[]; recent: Recent[] };
const blocked = (l: Lot) => (l.state === "held" ? "On hold" : l.state === "look" ? "Look at the pack first" : l.expired ? "Expired" : null);

/** Choose the ward once, then send one medicine after another: type, Enter, quantity, Enter. */
export function Issue({ lotId }: { lotId?: number }) {
  const [q, setQ] = useState("");
  const [result, setResult] = useState<{ q: string; lots: Lot[] } | null>(null);
  const found = result?.lots;
  const [lot, setLot] = useState<Lot | null>(null);
  const [qty, setQty] = useState("");
  const [place, setPlace] = useState("");
  const [other, setOther] = useState(false);
  const [p, setP] = useState<Places | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState<{ text: string; undo: (() => Promise<void>) | null } | null>(null);
  const search = useRef<HTMLInputElement>(null), amount = useRef<HTMLInputElement>(null), latest = useRef(0);
  const fail = (e: ApiError) => setError(e.message);
  const load = () => api<Places>("/places").then((r) => { setP(r); if (!r.places.length) setOther(true); }).catch(fail);
  useEffect(() => { void load(); if (lotId) api<Trail>(`/lots/${lotId}`).then(setLot).catch(fail); else search.current?.focus({ preventScroll: true }); }, [lotId]);
  useEffect(() => { if (lot) amount.current?.focus({ preventScroll: true }); }, [lot]);
  useEffect(() => {
    const n = ++latest.current;
    if (!q.trim()) { setResult(null); return; }
    const t = setTimeout(() => api<StockResult>(`/stock?${new URLSearchParams({ q })}`).then((r) => { if (n === latest.current) setResult({ q, lots: r.lots.filter((l) => l.left > 0).sort((a, b) => a.product.localeCompare(b.product) || (a.expiry || "9").localeCompare(b.expiry || "9")) }); }).catch(fail), 140);
    return () => clearTimeout(t);
  }, [q]);

  const pick = (l: Lot) => { setLot(l); setDone(null); setError(null); };
  // Enter picks the batch only when exactly one matches what is typed now, never an older search
  const enter = () => { if (result?.q === q && result.lots.length === 1 && !blocked(result.lots[0]!)) pick(result.lots[0]!); };
  const n = /^\d+$/.test(qty.trim()) ? Number(qty) : 0, to = place.trim(), over = !!lot && n > lot.left, stop = lot && blocked(lot);
  async function send(e: FormEvent) {
    e.preventDefault(); if (!lot || !n || !to || over) return;
    setBusy(true); setError(null); setDone(null);
    const what = `issue ${lot.id} ${n} ${to} ${lot.left}`;
    try {
      const t = await api<Trail>("/issues", "POST", { lot_id: lot.id, qty: n, place: to, request_id: requestId(what) }); requestDone(what);
      const at = t.places.find((x) => x.name.toLowerCase() === to.toLowerCase().replace(/\s+/g, " "));
      setDone({ text: `${n} of ${lot.product}, batch ${lot.batch || "not printed"}, sent to ${at?.name ?? to}. ${t.left} left.`, undo: at ? async () => {
        const u = `undo ${what}`;
        try { await api("/returns", "POST", { lot_id: lot.id, qty: n, place_id: at.id, request_id: requestId(u) }); setDone({ text: `Undone. ${n} of ${lot.product} are back in the store.`, undo: null }); await load(); } catch (x) { fail(x as ApiError); }
      } : null });
      setLot(null); setQty(""); setQ(""); setPlace(at?.name ?? to); setOther(false); await load(); search.current?.focus({ preventScroll: true });
      if (lotId) history.replaceState(null, "", "#/issue");
    } catch (x) { fail(x as ApiError); } finally { setBusy(false); }
  }
  const step = (k: string, label: string) => <h2 className="mb-2 flex items-center gap-2.5 text-lg font-semibold"><span aria-hidden className="grid size-7 place-items-center rounded-full bg-ink text-sm text-white">{k}</span>{label}</h2>;
  const tile = (on: boolean) => `min-h-13 rounded-lg px-5 font-medium ${on ? "bg-green text-white" : "border border-ink/20 bg-card hover:border-ink/60"}`;
  return (
    <>
      <Head title="Issue stock" sub="Choose where it goes, then send one medicine after another." />
      <div className="grid grid-cols-[minmax(0,1fr)] items-start gap-x-10 gap-y-9 xl:grid-cols-[minmax(0,1.45fr)_minmax(0,1fr)]">
        <div className="space-y-7">
          {done && <div role="status" className="flex flex-wrap items-center justify-between gap-x-6 rounded-xl border border-green/40 bg-wash px-5 py-3"><p>{done.text}</p>{done.undo && <button type="button" className="link min-h-11" onClick={() => void done.undo?.()}>Undo</button>}</div>}
          {error && <Failed message={error} />}
          <section>{step("1", "Send to")}
            <div className="flex flex-wrap gap-2">
              {[...(p?.places.slice(0, 12) ?? [])].sort((a, b) => a.name.localeCompare(b.name)).map((x) => <button key={x.id} type="button" aria-pressed={!other && place === x.name} className={tile(!other && place === x.name)} onClick={() => { setPlace(x.name); setOther(false); }}>{x.name}</button>)}
              {!!p?.places.length && <button type="button" aria-pressed={other} className={tile(other)} onClick={() => { setOther(true); setPlace(""); }}>New place</button>}
            </div>
            {other && <label className="mt-3 block max-w-md"><span className="mb-1 block text-sm font-medium">Name of the ward or counter</span><input className="field" maxLength={60} value={place} autoFocus={!!p?.places.length} onChange={(e) => setPlace(e.target.value)} /></label>}
          </section>
          <section>{step("2", lot ? "How many" : "Medicine")}
            {!lot ? <>
              <label className="relative block"><span className="sr-only">Medicine or batch number</span><span className="pointer-events-none absolute top-1/2 left-4 -translate-y-1/2 text-soft"><Search /></span><input ref={search} type="search" placeholder="Medicine or batch number" className="field min-h-14 pl-12 text-lg placeholder:text-soft" value={q} autoComplete="off" spellCheck={false} onChange={(e) => setQ(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter") enter(); }} /></label>
              {found && (found.length === 0 ? <p className="mt-3">No batch in stock matches “{q.trim()}”.</p> : (
                <ul className="sheet mt-3 divide-y divide-rule overflow-hidden">{found.slice(0, 30).map((l) => {
                  const why = blocked(l), first = !why && found.filter((x) => x.product === l.product && !blocked(x)).length > 1 && found.find((x) => x.product === l.product && !blocked(x)) === l;
                  return <li key={l.id}><button type="button" disabled={!!why} onClick={() => pick(l)} className={`grid min-h-16 w-full grid-cols-[1fr_auto] items-center gap-x-4 px-5 py-2 text-left disabled:cursor-not-allowed ${l.state === "held" ? "bg-stopwash" : why ? "bg-paper" : "hover:bg-wash"}`}>
                    <span><span className="block font-medium">{l.product}</span><span className="text-sm"><Batch>{l.batch}</Batch><span className="ml-4 text-soft">{month(l.expiry)}</span></span></span>
                    <span className="text-right">{why ? <span className={`font-semibold ${l.state === "held" ? "text-stop" : ""}`}>{why}</span> : <><b className="block text-lg font-semibold">{l.left}</b><span className={`text-sm ${first ? "font-medium text-green" : "text-soft"}`}>{first ? "Use first, expires soonest" : "in store"}</span></>}</span>
                  </button></li>;
                })}</ul>
              ))}
            </> : (
              <div className="sheet p-5">
                <div className="flex items-start justify-between gap-4"><div><p className="text-xl font-semibold">{lot.product}</p><p className="mt-1 flex flex-wrap items-baseline gap-x-5"><Batch className="text-lg!">{lot.batch}</Batch><span className="text-soft">{month(lot.expiry)}{lot.expiry && `, ${timeLeft(lot.expiry).toLowerCase()}`}</span></p></div>
                  <button type="button" className="link min-h-11 shrink-0" onClick={() => { setLot(null); setError(null); }}>Change</button></div>
                {stop ? <p className="note mt-4">{stop}. This batch cannot be issued. <a className="link" href={`#/lot/${lot.id}`}>Open its trail</a></p> : (
                  <form onSubmit={(e) => void send(e)} className="mt-5">
                    <div className="flex flex-wrap items-end gap-4"><label><span className="mb-1 block text-sm font-medium">Quantity</span><input ref={amount} className="field min-h-16 w-36 text-3xl font-semibold" inputMode="numeric" autoComplete="off" value={qty} aria-invalid={over} aria-describedby="over" onChange={(e) => setQty(e.target.value)} /></label>
                      <p className="pb-3 text-soft">of <b className="text-xl font-semibold text-ink">{lot.left}</b> in store{n > 0 && !over && <>, leaves <b className="text-xl font-semibold text-ink">{lot.left - n}</b></>}</p></div>
                    <p id="over" className="mt-1 min-h-6 text-sm font-medium">{over ? `Only ${lot.left} left in this batch.` : qty && !n ? "Type a whole number." : n && !to ? "Now choose where it goes, above." : ""}</p>
                    <button className="btn btn-main mt-2 min-h-14 w-full text-lg" disabled={busy || !n || !to || over}>{busy ? "Saving" : n && to && !over ? `Issue ${n} to ${to}` : "Issue stock"}</button>
                  </form>
                )}
              </div>
            )}
          </section>
        </div>
        <Section id="recent" title="Latest movements">
          {!p ? <p className="text-soft">{error ? "Could not be loaded." : "Loading"}</p> : p.recent.length === 0 ? <p className="sheet px-5 py-4 text-soft">Nothing issued yet.</p> : (
            <ul className="sheet divide-y divide-rule overflow-hidden">{p.recent.map((r) => (
              <li key={r.id}><a href={`#/lot/${r.lot_id}`} className="grid grid-cols-[3rem_1fr_auto] items-center gap-x-3 px-5 py-2.5 hover:bg-wash"><b className="text-lg font-semibold">{r.kind === "issue" ? "−" : "+"}{r.qty}</b><span className="min-w-0"><span className="block font-medium">{r.product}</span>
                <span className="text-sm text-soft">{r.kind === "issue" ? "To" : "Back from"} {r.place}<span className="batch ml-3">{r.batch}</span></span></span><span className="text-sm text-soft">{ago(r.created_at)}</span></a></li>))}</ul>
          )}
        </Section>
      </div>
    </>
  );
}
