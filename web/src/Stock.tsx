import { useEffect, useRef, useState } from "react";
import { api, ApiError, count, month, notListed, plural, timeLeft, type Lot, type StockResult } from "./api";
import { Batch, Empty, Failed, Files, Head, Loading } from "./ui";

const start = { q: "", expiry: "", distributor: "", finished: false };
let kept = start; // filters survive opening a batch and coming back
const COLS = "md:grid-cols-[minmax(0,1.3fr)_minmax(0,1.9fr)_4rem_4.5rem_minmax(0,1.05fr)_minmax(0,1.1fr)]";
const PAGE = 60;

export function Stock() {
  const [f, setF] = useState(kept);
  const [d, setD] = useState<StockResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [again, setAgain] = useState(0);
  const [only, setOnly] = useState<"" | "held" | "look">("");
  const [shown, setShown] = useState(PAGE);
  const latest = useRef(0);
  useEffect(() => { // "more in Stock" in the search box hands its words over here
    const take = () => { const q = sessionStorage.getItem("stock"); if (q !== null) { sessionStorage.removeItem("stock"); setF({ ...start, q }); } };
    take(); addEventListener("stock-search", take); return () => removeEventListener("stock-search", take);
  }, []);
  useEffect(() => {
    kept = f; const n = ++latest.current;
    const t = setTimeout(() => {
      api<StockResult>(`/stock?${new URLSearchParams({ q: f.q, expiry: f.expiry, finished: String(f.finished), ...(f.distributor && { distributor: f.distributor }) })}`)
        .then((r) => { if (n === latest.current) { setD(r); setError(null); setShown(PAGE); } }).catch((e: ApiError) => { if (n === latest.current) setError(e.message); });
    }, d ? 140 : 0);
    return () => clearTimeout(t);
  }, [f, again]);
  if (error) return <Failed message={error} retry={() => { setError(null); setAgain(again + 1); }} />;
  if (!d) return <Loading what="Loading stock" />;
  if (d.total + d.finished === 0) return <><Head title="Stock" /><Empty title="Nothing in stock yet"><p>Medicines appear here when you save a purchase bill.</p><a className="btn btn-main mt-4" href="#/bills">Add a bill</a></Empty></>;
  const n = { held: d.lots.filter((l) => l.state === "held").length, look: d.lots.filter((l) => l.state === "look").length };
  const pick = only && n[only] ? only : "", lots = pick ? d.lots.filter((l) => l.state === pick) : d.lots;
  const groups = [...lots.reduce((m, l) => m.set(l.product.toUpperCase(), [...(m.get(l.product.toUpperCase()) ?? []), l]), new Map<string, Lot[]>()).values()];
  const rank = (g: Lot[]) => (g.some((l) => l.state === "held") ? 0 : g.some((l) => l.state === "look") ? 1 : 2);
  groups.sort((a, b) => rank(a) - rank(b)); // stops first, then by name as the server sent them
  const chip = (k: "" | "held" | "look", label: string, num: number) => <button type="button" aria-pressed={pick === k} disabled={k !== "" && !num} onClick={() => setOnly(k)} className={`min-h-11 rounded-lg px-4 font-medium disabled:opacity-45 ${pick === k ? "bg-ink text-white" : "border border-ink/20 bg-card hover:border-ink/60"}`}>{label} <span className={k === "held" && num ? (pick === k ? "" : "font-semibold text-stop") : pick === k ? "" : "text-soft"}>{num}</span></button>;
  return (
    <section aria-labelledby="stock">
      <Head id="stock" title="Stock" sub={d.list.sample ? <>Checked against a <b className="font-semibold text-ink">sample</b> of {d.list.batches} failed batches, not the full CDSCO list.</> : <>Every batch is checked against {count(d.list.batches)} failed batches, up to {d.list.up_to}.</>}><div className="flex flex-wrap items-center gap-2"><a className="btn lg:hidden" href="#/expiry">Expiry and returns</a><Files path="stock" query={String(new URLSearchParams({ q: f.q, expiry: f.expiry, finished: String(f.finished), ...(f.distributor && { distributor: f.distributor }) }))} /></div></Head>
      <form role="search" aria-label="Filter the list" className="grid grid-cols-2 gap-2 lg:grid-cols-[1.5fr_1fr_1.4fr]" onSubmit={(e) => e.preventDefault()}>
        <label className="col-span-2 lg:col-span-1"><span className="sr-only">Filter by medicine or batch number</span><input type="search" placeholder="Filter by medicine or batch" className="field placeholder:text-soft" value={f.q} autoComplete="off" spellCheck={false} onChange={(e) => setF({ ...f, q: e.target.value })} /></label>
        <label><span className="sr-only">Expiry</span><select className="field" value={f.expiry} onChange={(e) => setF({ ...f, expiry: e.target.value })}>
          <option value="">Any expiry</option><option value="expired">Expired</option><option value="3">Expires within 3 months</option><option value="6">Expires within 6 months</option><option value="12">Expires within 12 months</option><option value="none">Expiry not printed</option></select></label>
        <label><span className="sr-only">Distributor</span><select className="field" value={f.distributor} onChange={(e) => setF({ ...f, distributor: e.target.value })}>
          <option value="">Any distributor</option>{d.distributors.map((x) => <option key={x.id} value={x.id}>{x.name}</option>)}</select></label>
      </form>
      <div className="mt-3 mb-3 flex flex-wrap items-center gap-2">{chip("", "All", d.lots.length)}{chip("held", "On hold", n.held)}{chip("look", "Look at the pack", n.look)}
        {d.finished > 0 && <label className="ml-auto flex min-h-11 items-center gap-2"><input type="checkbox" className="size-5 accent-green" checked={f.finished} onChange={(e) => setF({ ...f, finished: e.target.checked })} />Show finished batches ({d.finished})</label>}</div>
      <p aria-live="polite" className="sr-only">{plural(lots.length, "batch", "batches")} shown</p>
      {lots.length === 0 ? <Empty title="No batch matches"><button type="button" className="link min-h-11" onClick={() => { setF(start); setOnly(""); }}>Clear the filters</button></Empty> : (
        <div className="sheet overflow-clip">
          <div aria-hidden className="hidden grid-cols-[minmax(0,1fr)_minmax(0,2.9fr)] border-b border-line text-sm text-soft md:block xl:grid"><span className="hidden px-5 py-2 xl:block">Medicine</span><span className={`grid gap-x-4 px-4 py-2 lg:px-5 ${COLS}`}>{["Batch", "Expiry", "In store", "At wards", "From bill", ""].map((h, i) => <span key={h + i} className={i === 2 || i === 3 ? "text-right" : i === 4 ? "pl-3" : ""}>{h}</span>)}</span></div>
          {groups.slice(0, shown).map((g) => <Medicine key={g[0]!.product.toUpperCase()} lots={g} />)}
        </div>)}
      {groups.length > shown && <button type="button" className="btn mt-4" onClick={() => setShown(shown + PAGE)}>Show more medicines ({groups.length - shown})</button>}
      {lots.length > 0 && <p className="mt-3 text-sm text-soft">Batches with no mark: {notListed(d.list).replace("Not", "not")}.</p>}
    </section>
  );
}

/** One medicine, as a ledger keeps it: the name once, its batches beside it, the one that expires first on top. */
function Medicine({ lots }: { lots: Lot[] }) {
  const left = lots.reduce((s, l) => s + l.left, 0);
  return (
    <section aria-label={lots[0]!.product} className="border-b border-line last:border-0 xl:grid xl:grid-cols-[minmax(0,1fr)_minmax(0,2.9fr)]">
      <div className="flex items-baseline justify-between gap-3 px-4 pt-3 lg:px-5 xl:block xl:border-r xl:border-rule xl:py-3"><h2 className="font-semibold">{lots[0]!.product}</h2><p className={`shrink-0 text-sm text-soft ${lots.length === 1 ? "hidden xl:block" : ""}`}><b className="text-base font-semibold text-ink">{count(left)}</b> in store{lots.length > 1 && <span className="hidden xl:inline">, {lots.length} batches</span>}</p></div>
      <ul className="flex flex-col divide-y divide-rule">{lots.map((l) => (
        <li key={l.id} className={`relative grid flex-1 grid-cols-[minmax(0,1fr)_auto] items-center gap-x-4 px-4 py-2 md:min-h-13 lg:px-5 ${COLS} ${l.state === "held" ? "bg-stopwash" : "hover:bg-wash/60"}`}>
          <a href={`#/lot/${l.id}`} className="py-1 break-all after:absolute after:inset-0"><Batch className={`font-semibold ${l.state === "held" ? "text-stop" : ""}`}>{l.batch}</Batch></a>
          <span className="order-3 text-sm whitespace-nowrap md:order-none md:text-base">{l.expired ? <b className="font-semibold">Expired {month(l.expiry)}</b> : <>{month(l.expiry)}{l.expiry && <span className="ml-2 text-sm text-soft">{timeLeft(l.expiry).toLowerCase()}</span>}</>}</span>
          <span className="text-right text-lg font-semibold">{l.left}</span>
          <span title={l.at.map((p) => `${p.name} ${p.qty}`).join(", ")} className="order-4 text-right text-sm text-soft md:order-none md:text-base">{l.out ? <><span className="md:hidden">At wards </span>{l.out}</> : ""}</span>
          <span className="relative z-10 order-5 w-fit text-sm md:order-none md:pl-3">{l.sources.map((s) => <a key={s.row_id} href={`#/bill/${s.bill_id}/${s.row_id}`} className="link mr-3 inline-flex min-h-9 items-center">{s.bill_no}{l.sources.length > 1 ? ` (${s.qty})` : ""}</a>)}</span>
          <span className="relative z-10 order-6 justify-self-end text-right text-sm">{l.state === "held" ? <b className="font-semibold text-stop">On hold</b> : l.state === "look" ? <b className="font-semibold">Look at the pack</b> : l.cleared ? "Listed number, marked as a different batch" : !l.batch ? <span className="text-soft">Cannot be checked</span> : l.left > 0 && !l.expired ? <a href={`#/issue/${l.id}`} className="link inline-flex min-h-9 items-center">Issue</a> : null}</span>
        </li>))}</ul>
    </section>
  );
}
