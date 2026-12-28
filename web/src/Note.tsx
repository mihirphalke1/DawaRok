import { useEffect, useRef, useState } from "react";
import { api, ApiError, day, month, plural, rupees, type Note as N, type NoteLine } from "./api";
import { Back, Close, Print, Tick } from "./icons";
import { Batch, Failed, Files, Loading, Sure, type Ask } from "./ui";

/** One return note, laid out as the paper it becomes. A draft is typed into directly and saves by itself. */
export function Note({ id }: { id: number }) {
  const [n, setN] = useState<N | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [wrong, setWrong] = useState<Record<number, string>>({}); // a quantity the server refused, by batch
  const [asking, setAsking] = useState(false);
  const [busy, setBusy] = useState(false);
  const [find, setFind] = useState("");
  const [ask, setAsk] = useState<Ask | null>(null);
  const load = () => { setError(null); api<N>(`/notes/${id}`).then(setN).catch((e: ApiError) => setError(e.message)); };
  useEffect(load, [id]);
  // Saves run one after another, so "Mark as sent" can never overtake the last thing typed.
  const line = useRef<Promise<unknown>>(Promise.resolve()), bad = useRef(wrong); bad.current = wrong;
  const save = (path: string, method: string, body?: unknown, lot?: number) => {
    const job = line.current.then(async () => {
      try { setN(await api<N>(`/notes/${id}${path}`, method, body)); setError(null); if (lot) { const { [lot]: _, ...rest } = bad.current; bad.current = rest; setWrong(rest); } return true; }
      catch (e) { const m = (e as ApiError).message; if (lot) { bad.current = { ...bad.current, [lot]: m }; setWrong(bad.current); } else setError(m); return false; }
    });
    line.current = job; return job;
  };
  if (!n) return error ? <div className="space-y-3"><Failed message={error} retry={load} /><a className="link" href="#/expiry">Back to expiry</a></div> : <Loading what="Opening the return note" />;
  const draft = n.status === "draft", short = n.lines.filter((l) => l.short), blocked = !n.lines.length || short.length > 0 || Object.keys(wrong).length > 0;
  const send = async () => {
    setBusy(true); await line.current;
    if (!Object.keys(bad.current).length && await save("/send", "POST")) { setAsking(false); dispatchEvent(new Event("changed")); scrollTo(0, 0); }
    setBusy(false);
  };
  const discard = async () => { try { await line.current; await api(`/notes/${id}`, "DELETE"); location.hash = "/expiry"; } catch (e) { setError((e as ApiError).message); } };
  const words = find.toUpperCase().split(/\s+/).filter(Boolean), more = n.more.filter((l) => words.every((w) => l.product.toUpperCase().includes(w) || l.batch.toUpperCase().includes(w)));
  return (
    <div className="mx-auto max-w-5xl">
      <Sure ask={ask} onClose={() => setAsk(null)} />
      <header className="mb-5 flex flex-wrap items-center justify-between gap-x-6 gap-y-3 print:hidden">
        <div className="flex items-center gap-3"><a href="#/expiry" aria-label="Back to expiry" className="btn size-12 shrink-0 px-0"><Back /></a><div><h1 className="text-2xl font-semibold">Return note {n.id}</h1><p className="text-soft">{draft ? "Draft. Everything you type is saved." : <span className="flex items-center gap-1.5 font-medium text-green"><Tick size={18} />Sent {day(n.sent_at!)}. The stock has left your register.</span>}</p></div></div>
        <div className="flex flex-wrap gap-2"><button type="button" className="btn" onClick={() => void line.current.then(() => window.print())}><Print size={20} />Print</button><Files path={`note/${n.id}`} /></div>
      </header>
      {error && <div className="mb-4 print:hidden"><Failed message={error} /></div>}
      <article aria-label={`Return note ${n.id}`} className="sheet px-4 py-6 sm:px-8 sm:py-8 print:border-0 print:bg-white print:p-0">
        {n.synthetic && <p className="mb-4 w-fit border border-ink px-3 py-1 text-sm font-semibold">Practice note. All bills and stock on it are synthetic.</p>}
        <div className="flex flex-wrap items-start justify-between gap-x-10 gap-y-4"><h2 className="text-2xl font-semibold">Goods returned</h2>
          <p className="text-right"><b className="font-semibold">Note {n.id}{draft && ", draft"}</b><span className="block text-soft print:text-ink">{day(n.sent_at ?? n.created_at)}</span></p></div>
        <div className="mt-5 grid gap-x-10 gap-y-4 sm:grid-cols-2">
          <div><p className="text-sm text-soft">From</p>{draft ? <><Typed label="Your store's name" value={n.from_name} placeholder="Your store's name" max={80} className="mt-1 text-lg font-semibold print:hidden" onSave={(v) => save("", "PATCH", { from_name: v })} /><p className="hidden text-lg font-semibold print:block">{n.from_name || " "}</p></> : <p className="text-lg font-semibold">{n.from_name || "Not written"}</p>}</div>
          <div><p className="text-sm text-soft">To</p><p className={`text-lg font-semibold print:mt-0 print:pt-0 ${draft ? "mt-1 sm:pt-2.5" : ""}`}>{n.distributor}</p></div>
        </div>
        {n.lines.length === 0 ? <p className="mt-7 border-y border-line py-6 text-soft">No medicines on this note yet. Add them below.</p> : (
          <div className="mt-7"><div aria-hidden className={`hidden gap-x-3 border-b-2 border-ink pb-1.5 text-sm font-medium md:grid print:grid ${ROW}`}>{["", "Medicine", "Batch", "Expiry", "Bill", "Rate", "Quantity", "Amount", ""].map((h, i) => <span key={i} className={`${i > 4 ? "text-right" : ""} ${i === 4 || i === 5 ? "hidden xl:block print:block" : ""}`}>{h}</span>)}</div>
            <ol className="divide-y divide-line border-b border-ink">{n.lines.map((l, i) => <Line key={l.lot_id} l={l} i={i} draft={draft} wrong={wrong[l.lot_id]} save={save} ask={setAsk} />)}</ol></div>)}
        <div className="mt-4 flex justify-end gap-10"><p>{plural(n.packs, "pack")}</p><p className="text-right"><b className="text-xl font-semibold">{rupees(n.worth) ?? "No rates"}</b></p></div>
        <p className="mt-1 text-right text-sm text-soft print:text-ink">At the rates on your bills. Discount and GST are not worked out.{n.unpriced > 0 && ` ${plural(n.unpriced, "row has", "rows have")} no rate.`}</p>
        <div className={`mt-5 ${n.remarks ? "" : "print:hidden"}`}><p className="text-sm text-soft">Remarks</p>{draft ? <><Typed label="Remarks" value={n.remarks} placeholder="Transport, contact, or anything the distributor should know" max={300} className="mt-1 print:hidden" onSave={(v) => save("", "PATCH", { remarks: v })} /><p className="hidden print:block">{n.remarks || " "}</p></> : <p>{n.remarks || "None"}</p>}</div>
        <div className="mt-16 hidden grid-cols-2 gap-16 print:grid">{["Given by, name and signature", "Received by, name, signature and stamp"].map((t) => <p key={t} className="border-t border-ink pt-1.5 text-sm">{t}</p>)}</div>
      </article>
      {draft && <div className="print:hidden">
        <section aria-labelledby="send" className="sheet mt-5 p-5">
          {asking ? <><h2 id="send" className="text-xl font-semibold">Have the goods left the store?</h2><p className="mt-1">{plural(n.packs, "pack")} will leave your stock. After this the note cannot be changed.</p>
            <div className="mt-4 flex flex-wrap gap-2"><button type="button" autoFocus className="btn btn-main" disabled={busy || blocked} onClick={() => void send()}>{busy ? "Saving" : "Yes, mark as sent"}</button><button type="button" className="btn" disabled={busy} onClick={() => setAsking(false)}>Not yet</button></div></>
            : <div className="flex flex-wrap items-center justify-between gap-x-8 gap-y-3"><div><h2 id="send" className="text-lg font-semibold">When the goods leave</h2><p className="text-soft">{short.length ? "A quantity on this note is more than you have now. Correct it first." : Object.keys(wrong).length ? "Correct the quantity marked above first." : "Print the note, hand it over with the goods, then mark it as sent. Until then your stock stays the same."}</p></div>
              <button type="button" className="btn btn-main w-full sm:w-auto" disabled={blocked} onClick={() => setAsking(true)}>Mark as sent</button></div>}
        </section>
        {n.more.length > 0 && <section aria-labelledby="more" className="mt-8"><h2 id="more" className="text-lg font-semibold">Add another batch from {n.distributor}</h2>
          <input type="search" className="field mt-2 max-w-md placeholder:text-soft" placeholder="Medicine or batch number" aria-label="Find a batch to add" value={find} onChange={(e) => setFind(e.target.value)} />
          <ul className="sheet mt-3 divide-y divide-rule">{more.slice(0, words.length ? 20 : 6).map((l) => (
            <li key={l.id} className="grid min-h-14 grid-cols-[1fr_auto] items-center gap-x-4 px-5 py-2"><span className="min-w-0"><span className="block font-medium">{l.product}</span><span className="text-sm text-soft"><Batch className="text-ink">{l.batch}</Batch><span className="ml-3">{month(l.expiry)}</span><span className="ml-3">{l.can} in store</span>{l.state === "held" && <b className="ml-3 font-semibold text-stop">On hold</b>}</span></span>
              <button type="button" className="btn" onClick={() => void save(`/lines/${l.id}`, "PUT", { qty: l.can })}>Add<span className="sr-only"> {l.product}, batch {l.batch}</span></button></li>))}
            {more.length === 0 && <li className="px-5 py-4 text-soft">No batch matches.</li>}</ul>
          {!words.length && n.more.length > 6 && <p className="mt-2 text-sm text-soft">{n.more.length - 6} more. Type to find them.</p>}</section>}
        <button type="button" className="mt-6 min-h-11 text-soft underline underline-offset-4 hover:text-ink" onClick={() => setAsk({ title: "Discard this draft?", text: "The note is removed. Nothing has left your stock.", yes: "Discard draft", act: discard })}>Discard this draft</button></div>}
    </div>
  );
}
const ROW = "md:grid-cols-[1.4rem_minmax(0,1fr)_7.6rem_4.8rem_5rem_6rem_2.5rem] xl:grid-cols-[1.4rem_minmax(0,1fr)_7.6rem_4.8rem_5.2rem_4.6rem_5rem_6rem_2.5rem] print:grid-cols-[1.4rem_minmax(0,1fr)_7rem_4.6rem_5rem_4.2rem_4.4rem_5.4rem_0rem]";

function Line({ l, i, draft, wrong, save, ask }: { ask: (a: Ask) => void; l: NoteLine; i: number; draft: boolean; wrong?: string; save: (p: string, m: string, b?: unknown, lot?: number) => Promise<boolean> }) {
  const [qty, setQty] = useState(String(l.qty));
  useEffect(() => { setQty(String(l.qty)); }, [l.qty]);
  const keep = () => { const n = /^\d+$/.test(qty.trim()) ? Number(qty) : 0; if (n !== l.qty || wrong) void save(`/lines/${l.lot_id}`, "PUT", { qty: n }, l.lot_id); };
  const trouble = wrong ?? (l.short ? `Only ${l.can} can go back now` : null), gone = l.refused ? "text-soft line-through" : "";
  return (
    <li className={`grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-3 gap-y-1 py-2.5 break-inside-avoid ${ROW}`}>
      <span className="hidden text-soft md:block print:block">{i + 1}</span>
      <span className="min-w-0"><a href={`#/lot/${l.lot_id}`} className={`font-medium hover:underline ${gone}`}>{l.product}</a>
        {draft ? <Typed label={`Reason for returning ${l.product}`} value={l.reason} max={120} className="-ml-2 min-h-9! border-transparent! bg-transparent! px-2! text-sm! text-soft hover:border-ink/25! focus:border-ink/35! print:hidden" onSave={(v) => save(`/lines/${l.lot_id}`, "PUT", { qty: l.qty, reason: v }, wrong ? undefined : l.lot_id)} /> : null}
        <span className={`text-sm text-soft print:text-ink ${draft ? "hidden print:block" : "block"}`}>{l.refused ? "Not taken by the distributor. Back in your store." : l.reason}</span></span>
      <span className="order-3 md:order-none print:order-none"><Batch className={`${l.state === "held" ? "font-semibold text-stop print:text-ink" : ""} ${gone}`}>{l.batch}</Batch><span className="ml-3 text-sm text-soft md:hidden print:hidden">{month(l.expiry)}</span></span>
      <span className="hidden md:block print:block">{month(l.expiry)}</span>
      <a href={`#/bill/${l.bill_id}/${l.row_id}`} className="link hidden w-fit xl:block print:block print:text-ink print:no-underline">{l.bill_no}</a>
      <span className="hidden text-right xl:block print:block">{l.rate}</span>
      <span className="order-2 text-right md:order-none print:order-none">{draft ? <><input className={`field w-20 px-2 text-right font-semibold print:hidden ${trouble ? "border-2 border-ink" : ""}`} inputMode="numeric" aria-label={`Quantity of ${l.product}, batch ${l.batch}`} aria-invalid={!!trouble} value={qty} onChange={(e) => setQty(e.target.value)} onBlur={keep} onKeyDown={(e) => { if (e.key === "Enter") e.currentTarget.blur(); }} /><b className="hidden font-semibold print:inline">{l.qty}</b></> : <b className={`font-semibold ${gone}`}>{l.qty}</b>}</span>
      <span className={`order-4 text-right md:order-none print:order-none ${gone}`}>{rupees(l.worth)?.slice(1)}</span>
      <span className="order-5 col-span-2 md:order-none md:col-span-1 print:hidden">{draft ? <button type="button" aria-label={`Remove ${l.product}, batch ${l.batch}`} title="Remove" className="grid min-h-11 place-items-center text-soft hover:text-ink max-md:hidden" onClick={() => void save(`/lines/${l.lot_id}`, "DELETE", undefined, l.lot_id)}><Close size={18} /></button> : null}</span>
      {trouble && <p role="alert" className="order-6 col-span-full text-sm font-semibold md:col-start-2 print:hidden">{trouble}</p>}
      {draft ? <button type="button" className="order-7 min-h-11 justify-self-start text-sm text-soft underline underline-offset-4 md:hidden print:hidden" onClick={() => void save(`/lines/${l.lot_id}`, "DELETE", undefined, l.lot_id)}>Remove</button>
        : !l.refused && <button type="button" className="link order-7 col-span-full min-h-9 justify-self-start text-sm md:col-start-2 print:hidden" onClick={() => ask({ title: `Put ${l.qty} back in store?`, text: `${l.product}, batch ${l.batch}. Do this only if the distributor did not take it. The note will show it as not taken.`, yes: "Put back in store", act: () => save(`/lines/${l.lot_id}/refused`, "POST").then(() => dispatchEvent(new Event("changed"))) })}>Not taken? Put it back in store</button>}
    </li>
  );
}

/** A box that saves when it is left, or on Enter. */
function Typed({ value, label, placeholder, max, className = "", onSave }: { value: string; label: string; placeholder?: string; max: number; className?: string; onSave: (v: string) => Promise<boolean> }) {
  const [v, setV] = useState(value);
  useEffect(() => { setV(value); }, [value]);
  return <input className={`field placeholder:font-normal placeholder:text-soft ${className}`} aria-label={label} placeholder={placeholder} maxLength={max} value={v} onChange={(e) => setV(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter") e.currentTarget.blur(); }} onBlur={() => { if (v.trim() !== value) void onSave(v); }} />;
}
