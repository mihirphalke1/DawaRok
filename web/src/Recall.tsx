import { useEffect, useRef, useState } from "react";
import { api, ApiError, count, day, listMonth, plural, type Job, type LoadResult, type Overview, type RecallMatch } from "./api";
import { Decide } from "./Lot";
import { Next } from "./icons";
import { Batch, Failed, Files, Head, Loading, Section, Split } from "./ui";

export function Recall({ demo }: { demo: boolean }) {
  const [d, setD] = useState<Overview | null>(null);
  const [job, setJob] = useState<Job | null>(null);
  const [result, setResult] = useState<LoadResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const file = useRef<HTMLInputElement>(null);
  const load = () => api<Overview>("/recall").then((o) => { setD(o); if (o.job.running) setJob(o.job); }).catch((e: ApiError) => setError(e.message));
  useEffect(() => { void load(); }, []);
  const running = !!job?.running;
  const heard = (j: Job) => {
    setJob(j);
    if (j.running) return;
    if (j.error) setError(j.error); else if (j.result) setResult(j.result);
    void load(); dispatchEvent(new Event("changed"));
  };
  useEffect(() => {
    if (!running) return;
    const t = setInterval(() => api<Job>("/recall/cdsco").then(heard).catch((e: ApiError) => { setJob(null); setError(e.message); }), 1000);
    return () => clearInterval(t);
  }, [running]);
  const begin = () => { setError(null); setResult(null); };
  const fetchList = () => { begin(); setBusy(true); api<Job>("/recall/cdsco", "POST").then(heard).catch((e: ApiError) => setError(e.message)).finally(() => setBusy(false)); };
  const upload = async (f?: File) => {
    if (!f) return; begin(); setBusy(true); const b = new FormData(); b.append("file", f);
    try { setResult(await api<LoadResult>("/recall/file", "POST", b)); await load(); dispatchEvent(new Event("changed")); } catch (e) { setError((e as ApiError).message); } finally { setBusy(false); }
  };
  const decide = async (m: RecallMatch, decision: "hold" | "not_same", note: string | null) => {
    setBusy(true); setError(null);
    try { await api(`/recall/matches/${m.id}`, "POST", { decision, note }); await load(); dispatchEvent(new Event("changed")); return true; } catch (e) { setError((e as ApiError).message); return false; } finally { setBusy(false); }
  };
  if (!d) return error ? <Failed message={error} retry={() => { setError(null); void load(); }} /> : <Loading what="Opening recall" />;
  const l = d.list, open = d.matches.filter((m) => m.decision === "open"), hold = d.matches.filter((m) => m.decision === "hold"), settled = d.matches.filter((m) => m.decision === "not_same");
  const total = job?.total ?? 0, done = Math.min(job?.done ?? 0, total);
  return (
    <div className="space-y-8">
      <div><Head title="Recall" sub="Load the newest government list. Everything you have ever received is checked again, even what has already gone to a ward." />
        <section aria-label="The failed list" className="sheet flex flex-wrap items-center justify-between gap-x-10 gap-y-5 p-5 sm:p-6">
          <dl className="grid grid-cols-2 gap-x-10 gap-y-4 sm:flex [&_dd]:text-2xl sm:[&_dd]:text-3xl"><div><dd className="text-3xl font-semibold">{l.up_to}</dd><dt className="mt-1 text-sm text-soft">newest month in {l.sample ? "this sample" : "your list"}</dt></div><div><dd className="text-3xl font-semibold">{count(l.batches)}</dd><dt className="mt-1 text-sm text-soft">failed batches since {l.since}</dt></div><div><dd className="text-3xl font-semibold">{count(d.lots)}</dd><dt className="mt-1 text-sm text-soft">batches you have received</dt></div></dl>
          <div className="flex flex-wrap gap-2">
            <button type="button" className="btn btn-main min-h-14 grow px-6 sm:grow-0" disabled={running || busy} onClick={fetchList}>{demo ? "Load the newest CDSCO list (saved copy)" : "Get the newest list from CDSCO"}</button>
            <button type="button" className="btn min-h-14 grow sm:grow-0" disabled={running || busy} onClick={() => file.current?.click()}>Load a list file</button>
            <input ref={file} type="file" accept=".csv,text/csv" className="hidden" onChange={(e) => { void upload(e.target.files?.[0]); e.target.value = ""; }} /></div>
          {running && <div role="status" className="w-full border-t border-line pt-4"><p className="font-semibold">Asking the CDSCO website{total ? `: month ${Math.min(done + 1, total)} of ${total}` : ""}</p>
            <div aria-hidden className="mt-2 flex h-2 gap-0.5 overflow-hidden">{total ? Array.from({ length: total }, (_, i) => <span key={i} className={`flex-1 rounded-sm ${i < done ? "bg-green" : "bg-line"}`} />) : <span className="relative flex-1 overflow-hidden rounded-sm bg-line"><span className="sweep absolute inset-y-0 left-0 w-1/4 bg-green" /></span>}</div>
            <p className="mt-2 text-sm text-soft">You can keep working. Your stock is checked again when it finishes.</p></div>}
          {(l.sample || l.gaps.length > 0 || l.loaded_at) && <p className="w-full text-sm text-soft">{l.sample && <b className="font-semibold text-ink">This is a small sample, not the full CDSCO list. </b>}{l.gaps.length > 0 && <b className="font-semibold text-ink">Months not in this list: {l.gaps.slice(0, 6).join(", ")}{l.gaps.length > 6 ? ` and ${l.gaps.length - 6} more` : ""}. </b>}{l.loaded_at && `Loaded ${day(l.loaded_at)}.`}</p>}
        </section></div>
      {error && <Failed message={error} />}
      {result && <div role="status" className="rounded-xl border border-green/40 bg-wash px-5 py-4">{result.added === 0 ? `Nothing new. The list is still up to ${result.list.up_to}.` : <>
        <p className="text-xl font-semibold">{plural(result.failed, "failed batch", "failed batches")} and {plural(result.close, "close match", "close matches")} found</p><p>in the {plural(result.rechecked, "batch", "batches")} you have ever received. {count(result.added)} new list entries, up to {result.list.up_to}.</p></>}
        {!!job?.missed?.length && <p>These months could not be read: {job.missed.join(", ")}. Try again later.</p>}</div>}
      <Section id="hold" title="On hold" right={d.matches.length > 0 && <Files path="recall" />}>
        {hold.length === 0 ? <p className="sheet px-5 py-4 text-soft">{d.lots === 0 ? "Nothing in stock yet, so there is nothing to check." : `None of the ${plural(d.lots, "batch", "batches")} you have received is on the list up to ${l.up_to}.`}</p> : (
          <ul className="divide-y divide-stop/20 overflow-hidden rounded-xl border border-stop/35 bg-card">{hold.map((m) => (
            <li key={m.id}><a href={`#/lot/${m.lot.id}`} className="grid gap-x-8 gap-y-3 border-l-6 border-stop px-5 py-4 hover:bg-stopwash md:grid-cols-[1.25fr_1.1fr_1.35fr_auto] md:items-center">
              <span><span className="block text-lg leading-6 font-semibold">{m.lot.product}</span><Batch className="text-lg! font-semibold text-stop">{m.lot.batch}</Batch><span className="block text-sm text-soft">From {m.from.join(", ")}</span></span>
              <Split at={m.lot.at} left={m.lot.left} sent={m.lot.sent} held /><span className="text-sm text-soft"><span className="text-ink">Listed {listMonth(m.month)}.</span> {m.reason}</span><span className="hidden text-soft md:block"><Next /></span></a></li>))}</ul>
        )}</Section>
      {open.length > 0 && <Section id="look" title={`${plural(open.length, "batch", "batches")} to look at`}>
        <div className="grid grid-cols-[minmax(0,1fr)] gap-5 xl:grid-cols-2">{open.map((m) => <div key={m.id}><p className="mb-1.5 flex flex-wrap items-baseline justify-between gap-x-4"><a className="link inline-flex min-h-11 items-center" href={`#/lot/${m.lot.id}`}>{m.lot.product}</a><span className="text-sm text-soft">{m.lot.out ? `${m.lot.out} at wards, ` : ""}{m.lot.left} in store</span></p><Decide m={m} t={m.lot} busy={busy} decide={(x, n) => decide(m, x, n)} /></div>)}</div></Section>}
      {settled.length > 0 && <details><summary className="min-h-11 py-2 text-soft hover:text-ink">{plural(settled.length, "match", "matches")} already settled</summary>
        <ul className="sheet divide-y divide-rule overflow-hidden">{settled.map((m) => <li key={m.id}><a href={`#/lot/${m.lot.id}`} className="block px-5 py-2.5 hover:bg-wash"><span className="font-medium">{m.lot.product}</span> <Batch className="ml-2">{m.lot.batch}</Batch><span className="block text-sm text-soft">Not failed batch {m.failed_batch}. {m.note ?? "The pack was checked."}</span></a></li>)}</ul></details>}
    </div>
  );
}
