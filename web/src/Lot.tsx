import { useEffect, useState, type FormEvent } from "react";
import { api, ApiError, count, listMonth, month, requestDone, requestId, timeLeft, when, type Match, type Note, type Place, type Scan, type Trail } from "./api";
import { Back, Message, ScanIcon, Tag } from "./icons";
import { Notice } from "./Notice";
import { Scanner } from "./Scan";
import { TrailBands } from "./Trail";
import { Batch, Compare, Failed, ListStatus, Loading, Over, Paper, Section } from "./ui";

export function Lot({ id, printed }: { id: number; printed?: string }) {
  const [t, setT] = useState<Trail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [place, setPlace] = useState<number | null>(null);
  const [notice, setNotice] = useState(false);
  const load = () => { setError(null); api<Trail>(`/lots/${id}`).then(setT).catch((e: ApiError) => setError(e.message)); };
  useEffect(load, [id]);
  const run = async (path: string, body: unknown) => {
    setBusy(true); setError(null);
    try { setT(await api<Trail>(path, "POST", body)); dispatchEvent(new Event("changed")); return true; } catch (e) { setError((e as ApiError).message); return false; } finally { setBusy(false); }
  };
  if (!t) return error ? <Failed message={error} retry={load} /> : <Loading what="Opening the batch" />;
  // A label from another register could carry the same number for a different batch. Never show the wrong one.
  if (printed && printed !== t.batch.toUpperCase().replace(/[^A-Z0-9]/g, "")) return <div role="alert" className="note max-w-2xl"><p className="text-lg font-semibold">This label is from another register</p><p>It was printed for batch <Batch>{printed}</Batch>, which is not what this register holds under the same number.</p><a className="link inline-flex min-h-11 items-center" href="#/stock">Search your stock</a></div>;
  const giveBack = async (distributor_id: number) => {
    setBusy(true); setError(null);
    try { const n = await api<Note>("/notes", "POST", { distributor_id, lots: [id] }); location.hash = `/note/${n.id}`; } catch (e) { setError((e as ApiError).message); setBusy(false); }
  };
  const from = [...new Map(t.sources.map((s) => [s.distributor_id, s.distributor])).entries()], returns = t.left > 0 && (t.state === "held" || t.expired || timeLeft(t.expiry).match(/month/));
  const back = (p: Place, qty: number) => {
    const what = `return ${id} ${p.id} ${qty} ${p.net}`;
    return run("/returns", { lot_id: id, qty, place_id: p.id, request_id: requestId(what) }).then((ok) => { if (ok) requestDone(what); return ok; });
  };
  const live = t.matches.filter((m) => m.decision === (t.state === "held" ? "hold" : "open")), settled = t.matches.filter((m) => m.decision === "not_same");
  const moves = t.moves.filter((m) => place === null || m.place_id === place), at = t.places.filter((p) => p.net > 0);
  return (
    <div className="space-y-7">
      <header className="flex flex-wrap items-end justify-between gap-x-10 gap-y-5">
        <div className="flex min-w-0 items-start gap-3"><a href="#/stock" aria-label="Back to stock" className="btn mt-0.5 size-12 shrink-0 px-0"><Back /></a>
          <div className="min-w-0"><h1 className="text-xl font-semibold tracking-[-0.01em] md:text-3xl">{t.product}</h1>
            <p className="mt-2 flex flex-wrap items-baseline gap-x-6 gap-y-1"><Batch className={`text-2xl! font-semibold ${t.state === "held" ? "text-stop" : ""}`}>{t.batch}</Batch><span>{t.expiry ? <>{t.expired ? "Expired" : "Expires"} <b className="font-semibold">{month(t.expiry)}</b>{!t.expired && <span className="text-soft">, {timeLeft(t.expiry).toLowerCase()}</span>}</> : "No expiry printed"}</span></p>
            {live.length === 0 && <p className="mt-1.5"><ListStatus lot={{ ...t, match: null }} list={t.list} /></p>}</div></div>
        <div className="flex w-full flex-wrap gap-2 sm:w-auto">{t.left > 0 && !t.state && !t.expired && <a className="btn btn-main grow" href={`#/issue/${t.id}`}>Issue this batch</a>}
          {t.state === "held" && <button type="button" className="btn btn-main grow" onClick={() => setNotice(true)}><Message size={20} />Send a hold notice</button>}
          {returns && from.map(([d, name]) => <button key={d} type="button" className="btn grow" disabled={busy} onClick={() => void giveBack(d)}>{from.length > 1 ? `Return to ${name}` : "Add to a return note"}</button>)}
          <a className="btn grow" href={`#/label/${t.id}`}><Tag size={20} />{t.state === "held" ? "Hold label" : "Shelf label"}</a></div>
      </header>
      {error && <Failed message={error} />}
      {live.map((m) => <Decide key={m.id} m={m} t={t} busy={busy} decide={(decision, note) => run(`/recall/matches/${m.id}`, { decision, note })} />)}
      {notice && <Notice lot={t.id} onClose={() => setNotice(false)} />}
      <section aria-labelledby="trail" className="sheet p-4 sm:px-6 sm:py-5"><h2 id="trail" className="mb-4 text-lg"><b className="font-semibold">{count(t.received)}</b> received, <b className="font-semibold">{count(t.out)}</b> at wards, <b className="font-semibold">{count(t.left)}</b> in store{t.sent > 0 && <>, <b className="font-semibold">{count(t.sent)}</b> sent back</>}</h2><TrailBands t={t} place={place} onPlace={setPlace} /></section>
      <Section id="paper" title="On the paper" right={<span className="hidden text-sm text-soft sm:block">Cut from the photo of the bill</span>}>
        <ul className="space-y-3">{t.sources.map((s) => (
          <li key={s.row_id}>{s.outline && s.image ? <Paper src={s.image} outline={s.outline} label={`The line for ${t.product} on bill ${s.bill_no}`} /> : <p className="sheet px-5 py-3 text-soft">This line was not located in the photo.</p>}
            <p className="mt-1.5 text-sm"><a className="link inline-flex min-h-11 items-center" href={`#/bill/${s.bill_id}/${s.row_id}`}>Open bill {s.bill_no}</a><span className="ml-3 text-soft">{s.distributor}, {s.bill_date}. {s.qty} received.</span></p></li>))}</ul>
      </Section>
      <div className="grid grid-cols-[minmax(0,1fr)] items-start gap-x-10 gap-y-7 lg:grid-cols-2">
        <Section id="wards" title={t.state === "held" && at.length ? "Collect from wards" : "At wards and counters"}>
          {at.length === 0 ? <p className="sheet px-5 py-4 text-soft">{t.places.length ? "Everything issued has come back." : "None of this batch has been issued."}</p> : <ul className="sheet divide-y divide-rule">{at.map((p) => <TakeBack key={`${p.id}-${p.net}`} p={p} busy={busy} onBack={(q) => back(p, q)} />)}</ul>}
        </Section>
        <Section id="moves" title={place === null ? "Every movement" : `Movements, ${t.places.find((p) => p.id === place)?.name}`} right={place !== null && <button type="button" className="link min-h-9" onClick={() => setPlace(null)}>Show all</button>}>
          <ul className="sheet divide-y divide-rule">{moves.map((m) => (
            <li key={m.id} className="flex items-center justify-between gap-3 px-5 py-2.5"><span>{m.kind === "receive" ? <>Received from {m.distributor}, <a className="link -my-2 inline-flex min-h-11 items-center" href={`#/bill/${m.bill_id}/${m.row_id}`}>bill {m.bill_no}</a></> : m.kind === "issue" ? `Issued to ${m.place}` : m.kind === "return" ? `Back from ${m.place}` : <>{m.kind === "sent" ? "Sent back to" : "Not taken by"} {m.distributor}, <a className="link -my-2 inline-flex min-h-11 items-center" href={`#/note/${m.note_id}`}>note {m.note_id}</a></>}<span className="block text-sm text-soft">{when(m.created_at)}</span></span><b className="text-lg font-semibold">{m.kind === "issue" || m.kind === "sent" ? "−" : "+"}{m.qty}</b></li>
          ))}</ul>
        </Section>
      </div>
      {settled.map((m) => <p key={m.id} className="text-sm text-soft">Marked as not failed batch <span className="batch">{m.failed_batch}</span>{m.decided_at ? ` on ${when(m.decided_at)}` : ""}{m.note ? `: ${m.note}` : ""}.
        <button type="button" disabled={busy} className="link ml-2 min-h-11" onClick={() => void run(`/recall/matches/${m.id}`, { decision: "hold", note: null })}>Put on hold</button></p>)}
    </div>
  );
}

/** A match with the failed list. Close ones need a person. Exact ones are already on hold, and need a written reason to release. */
export function Decide({ m, t, busy, decide }: { m: Match; t: { batch: string }; busy: boolean; decide: (d: "hold" | "not_same", note: string | null) => Promise<boolean> }) {
  const [note, setNote] = useState("");
  const [asking, setAsking] = useState(false);
  const [scan, setScan] = useState(false);
  const [code, setCode] = useState<Scan | null>(null);
  const mine = t.batch.toUpperCase().replace(/[^A-Z0-9]/g, ""), says = code?.batch ? (code.key === m.failed_batch ? "failed" : code.key === mine ? "read" : "other") : null, from = says ? `The code on the pack says ${code!.batch}` : null;
  const facts = <p>Failed list, {listMonth(m.month)}: {m.product}{m.maker && `, made by ${m.maker.replace(/\.$/, "")}`}. {m.reason}</p>;
  if (m.decision === "open") return (
    <section className="sheet border-ink/25 p-5"><h2 className="text-xl font-semibold">Look at the pack</h2><p className="mt-1 mb-4">{m.why}. Read the number printed on the pack itself.</p><Compare read={t.batch} listed={m.failed_batch} /><div className="max-w-prose text-soft">{facts}</div>
      <div className="mt-4 flex flex-wrap gap-2"><button type="button" className={`btn ${says === "failed" ? "btn-main" : ""}`} disabled={busy} onClick={() => void decide("hold", says === "failed" ? from : null)}>The pack says <span className="batch">{m.failed_batch}</span></button>
        <button type="button" className={`btn ${says === "read" ? "btn-main" : ""}`} disabled={busy} onClick={() => void decide("not_same", says === "read" ? from : null)}>The pack says <span className="batch">{t.batch}</span></button>
        <button type="button" className="btn" disabled={busy} onClick={() => { setCode(null); setScan(true); }}><ScanIcon size={20} />Scan the pack</button></div>
      {code && <p role="status" className="mt-3 font-semibold">{says === "other" ? <>The code on the pack says <span className="batch">{code.batch}</span>, which is neither of these. Check that it is the right pack.</> : says ? <>{from}. Press the marked button to confirm.</> : code.problem}</p>}
      {scan && <Over title="Scan the pack" onClose={() => setScan(false)}><Scanner onCode={(s) => { setCode(s); setScan(false); }} /></Over>}</section>
  );
  return (
    <section className="overflow-hidden rounded-xl border border-stop/40 bg-stopwash"><h2 className="bg-stop px-5 py-2.5 text-xl font-semibold text-white">On hold. Do not issue</h2>
      <div className={asking ? "px-5 py-4" : "items-center justify-between gap-x-10 px-5 py-3 md:flex"}><div className="max-w-3xl">{facts}{m.note && <p className="mt-1 text-soft">{m.note}</p>}</div>
        {asking ? (
          <form className="mt-4 max-w-xl" onSubmit={(e: FormEvent) => { e.preventDefault(); void decide("not_same", note); }}>
            <label><span className="mb-1 block text-sm font-medium">Why is this not the failed batch?</span><input className="field" autoFocus value={note} maxLength={300} onChange={(e) => setNote(e.target.value)} /></label>
            <div className="mt-3 flex gap-2"><button className="btn" disabled={busy || !note.trim()}>Release the hold</button><button type="button" className="btn" onClick={() => setAsking(false)}>Cancel</button></div>
          </form>
        ) : <button type="button" className="min-h-11 shrink-0 underline underline-offset-4" onClick={() => setAsking(true)}>This is not the failed batch</button>}</div>
    </section>
  );
}

function TakeBack({ p, busy, onBack }: { p: Place; busy: boolean; onBack: (qty: number) => Promise<boolean> }) {
  const [qty, setQty] = useState(String(p.net)), n = /^\d+$/.test(qty.trim()) ? Number(qty) : 0;
  return (
    <li><form className="flex items-center justify-between gap-3 px-5 py-2.5" onSubmit={(e) => { e.preventDefault(); void onBack(n); }}>
      <span><span className="font-medium">{p.name}</span><span className="block text-sm text-soft">Holds {p.net}</span></span>
      <span className="flex shrink-0 gap-2"><input aria-label={`Quantity back from ${p.name}`} className="field w-20 text-right" inputMode="numeric" value={qty} onChange={(e) => setQty(e.target.value)} />
        <button className="btn" disabled={busy || n < 1 || n > p.net}>Take back</button></span>
    </form></li>
  );
}
