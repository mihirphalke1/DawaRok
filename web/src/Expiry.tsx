import { useEffect, useRef, useState } from "react";
import { api, ApiError, count, day, month, plural, rupees, timeLeft, type ExpiryView, type Group, type Note } from "./api";
import { Next } from "./icons";
import { Batch, Empty, Failed, Files, Head, Loading, Section } from "./ui";

const CHOICES = [1, 3, 6, 12], KEY = "expiry-months";
const saved = () => { const n = Number(localStorage.getItem(KEY)); return Number.isInteger(n) && n >= 1 && n <= 60 ? n : 3; };
const COLS = "md:grid-cols-[6.2rem_minmax(0,1fr)_7rem_4rem_4.2rem_4.6rem] xl:grid-cols-[7rem_minmax(0,1fr)_8.5rem_5rem_5rem_7rem_6rem]";

/** What expires inside the window the user sets, under the distributor who can take it back. */
export function Expiry() {
  const [months, setMonths] = useState(saved);
  const [typed, setTyped] = useState(() => (CHOICES.includes(saved()) ? "" : String(saved())));
  const [d, setD] = useState<ExpiryView | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const latest = useRef(0);
  const load = () => { const n = ++latest.current; setError(null); api<ExpiryView>(`/expiry?months=${months}`).then((r) => { if (n === latest.current) setD(r); }).catch((e: ApiError) => { if (n === latest.current) setError(e.message); }); };
  useEffect(() => { localStorage.setItem(KEY, String(months)); load(); }, [months]);
  const open = async (g: Group) => {
    setBusy(true); setError(null);
    try { const n = await api<Note>("/notes", "POST", { distributor_id: g.id, lots: g.lots.filter((l) => l.can > 0).map((l) => l.id) }); location.hash = `/note/${n.id}`; }
    catch (e) { setError((e as ApiError).message); setBusy(false); }
  };
  if (!d) return error ? <Failed message={error} retry={load} /> : <Loading what="Opening expiry" />;
  const worth = d.groups.reduce((s, g) => s + Number(g.worth ?? 0), 0), packs = d.groups.reduce((s, g) => s + g.packs, 0);
  const drafts = d.notes.filter((n) => n.status === "draft"), sent = d.notes.filter((n) => n.status === "sent");
  return (
    <>
      <Head title="Expiry" sub={d.batches ? <><b className="font-semibold text-ink">{plural(d.batches, "batch", "batches")}</b> expired, or will by the end of {month(d.until)}. {count(packs)} packs can go back{worth > 0 && <>, worth <b className="font-semibold text-ink">{rupees(String(worth))}</b> at your bill rates</>}.</> : <>Nothing in stock expires by the end of {month(d.until)}.</>}>
        {d.batches > 0 && <Files path={`expiry`} query={`months=${months}`} />}</Head>
      <fieldset className="mb-7"><legend className="mb-1.5 text-sm font-medium">Show what expires within</legend>
        <div className="flex flex-wrap items-center gap-2">{CHOICES.map((m) => <button key={m} type="button" aria-pressed={months === m} onClick={() => { setTyped(""); setMonths(m); }} className={`min-h-12 rounded-lg px-4 font-medium ${months === m ? "bg-ink text-white" : "border border-ink/20 bg-card hover:border-ink/60"}`}>{plural(m, "month")}</button>)}
          <label className="flex items-center gap-2"><input className="field w-20 text-right" inputMode="numeric" maxLength={2} placeholder="Other" aria-label="Another number of months, up to 60" value={typed}
            onChange={(e) => { const t = e.target.value.replace(/\D/g, ""); setTyped(t); if (+t >= 1 && +t <= 60) setMonths(+t); }} /><span>months</span></label></div></fieldset>
      {error && <div className="mb-5"><Failed message={error} /></div>}
      {d.groups.length === 0 && <Empty title="Nothing to send back"><p>Choose a longer window to look further ahead.</p></Empty>}
      <div className="space-y-8">{d.groups.map((g) => {
        const back = g.lots.filter((l) => l.can > 0).length;
        return (
          <section key={g.id} aria-labelledby={`g${g.id}`}>
            <div className="mb-2 flex flex-wrap items-end justify-between gap-x-6 gap-y-2"><div className="min-w-0"><h2 id={`g${g.id}`} className="text-lg font-semibold">{g.name}</h2><p className="text-sm text-soft">{plural(g.lots.length, "batch", "batches")}{g.expired > 0 && `, ${g.expired} already expired`}. {plural(g.packs, "pack")} in store{g.worth && `, ${rupees(g.worth)}`}{g.unpriced > 0 && ` (${g.unpriced} without a rate)`}.</p></div>
              {g.draft ? <a href={`#/note/${g.draft}`} onClick={(e) => { e.preventDefault(); void open(g); }} className="btn btn-main w-full sm:w-auto">Open the draft note</a> : <button type="button" className="btn btn-main w-full sm:w-auto" disabled={busy || back === 0} onClick={() => void open(g)}>Make a return note</button>}</div>
            <div className="sheet overflow-clip">
              <div aria-hidden className={`hidden gap-x-4 border-b border-line px-5 py-2 text-sm text-soft md:grid ${COLS}`}>{["Expires", "Medicine", "Batch", "In store", "At wards", "Value", "From bill"].map((h, i) => <span key={h} className={i === 5 ? "hidden text-right xl:block" : i > 2 && i < 5 ? "text-right" : i === 6 ? "pl-3" : ""}>{h}</span>)}</div>
              <ul className="divide-y divide-rule">{g.lots.map((l, i) => { const first = g.lots[i - 1]?.expiry !== l.expiry; return (
                <li key={l.id} className={`relative grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-4 gap-y-0.5 px-4 py-2.5 md:min-h-13 md:px-5 ${COLS} ${l.state === "held" ? "bg-stopwash" : "hover:bg-wash/60"}`}>
                  <span className={`order-3 text-sm md:order-none ${first ? "" : "md:invisible md:h-0"}`}><b className="font-semibold md:block md:text-base">{month(l.expiry)}</b><span className="ml-2 text-soft md:ml-0">{timeLeft(l.expiry)}</span></span>
                  <a href={`#/lot/${l.id}`} className="font-medium after:absolute after:inset-0">{l.product}{l.state === "held" && <b className="ml-2 text-sm font-semibold whitespace-nowrap text-stop">On hold</b>}</a>
                  <Batch className={`order-2 col-start-1 md:order-none md:col-start-auto ${l.state === "held" ? "text-stop" : ""}`}>{l.batch}</Batch>
                  <span className="text-right text-lg font-semibold max-md:order-1">{l.can}<span className="sr-only"> in store</span></span>
                  <span className={`order-4 col-span-2 text-sm text-soft md:order-none md:col-span-1 md:text-right md:text-base ${l.out ? "" : "max-md:hidden"}`}>{l.out ? <><span className="md:hidden">At wards </span>{l.out}</> : ""}</span>
                  <span className="hidden text-right xl:block">{rupees(l.worth)}</span>
                  <span className="relative z-10 hidden w-fit pl-3 text-sm md:block"><a className="link inline-flex min-h-9 items-center" href={`#/bill/${l.bill_id}/${l.row_id}`}>{l.bill_no}</a></span>
                </li>); })}</ul>
            </div>
            {g.lots.some((l) => l.can === 0) && <p className="mt-2 text-sm text-soft">Batches with 0 in store are all at wards. Take them back first to add them to a note.</p>}
          </section>); })}</div>
      {(drafts.length > 0 || sent.length > 0) && <Section id="notes" title="Return notes" className="mt-10">
        <ul className="sheet divide-y divide-rule">{[...drafts, ...sent].map((n) => (
          <li key={n.id}><a href={`#/note/${n.id}`} className="grid min-h-16 grid-cols-[1fr_auto_auto] items-center gap-x-5 px-5 py-2.5 hover:bg-wash"><span className="min-w-0"><span className="block font-medium">{n.distributor}</span><span className="text-sm text-soft">Note {n.id}, {plural(n.lines, "row")}, {plural(n.packs, "pack")}{n.refused > 0 && `. ${n.refused} not taken`}</span></span>
            <span className="text-right">{n.status === "draft" ? <b className="font-semibold">Draft</b> : <span className="text-soft">Sent {day(n.sent_at!)}</span>}</span><span className="text-soft"><Next size={20} /></span></a></li>))}</ul></Section>}
      {d.no_expiry > 0 && <p className="mt-6 text-sm text-soft">{plural(d.no_expiry, "batch has", "batches have")} no printed expiry date and cannot appear here.</p>}
    </>
  );
}
