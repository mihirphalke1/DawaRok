import { useEffect, useState } from "react";
import { ago, api, ApiError, count, listMonth, month, notListed, plural, timeLeft, type Latest, type Today as T } from "./api";
import { BillIcon, Next } from "./icons";
import { Batch, Empty, Failed, Head, Loading, Section, Split } from "./ui";

export function Today() {
  const [d, setD] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const load = () => { setError(null); api<T>("/today").then(setD).catch((e: ApiError) => setError(e.message)); };
  useEffect(load, []);
  if (error) return <Failed message={error} retry={load} />;
  if (!d) return <Loading what="Opening today" />;
  const t = d.totals, todo = d.drafts.length + d.look.length, out = d.held.reduce((s, l) => s + l.out, 0);
  const date = new Date().toLocaleDateString("en-IN", { weekday: "long", day: "numeric", month: "long" });
  if (!d.bills) return <><Head title={date} /><Empty title="Your register is empty"><p>Add a purchase bill. Its medicines, batches and expiry dates go into stock, and every batch is checked against {count(d.list.batches)} failed batches, up to {d.list.up_to}.</p><a href="#/bills" className="btn btn-main mt-4">Add the first bill</a></Empty></>;
  return (
    <>
      <Head title={date} sub={<><b className="font-semibold text-ink">{count(t.packs)}</b> packs in store, from {plural(t.batches, "batch", "batches")} of {plural(t.medicines, "medicine")}. <b className="font-semibold text-ink">{count(t.at_wards)}</b> out at wards and counters.</>} />
      {d.held.length > 0 ? (
        <section aria-labelledby="held" className="mb-8 overflow-hidden rounded-xl border border-stop/35 bg-card">
          <div className="flex flex-wrap items-baseline justify-between gap-x-6 bg-stop px-5 py-3 text-white"><h2 id="held" className="text-xl font-semibold">{plural(d.held.length, "failed batch", "failed batches")} on hold{out > 0 && `, ${plural(out, "pack")} to collect from wards`}</h2><p className="text-sm">On the government failed list. They cannot be issued.</p></div>
          <ul className="divide-y divide-stop/20">{d.held.map((l) => (
            <li key={l.id}><a href={`#/lot/${l.id}`} className="grid gap-x-8 gap-y-3 px-5 py-4 hover:bg-stopwash md:grid-cols-[1.25fr_1.1fr_1.35fr_auto] md:items-center">
              <span><span className="block text-lg leading-6 font-semibold">{l.product}</span><Batch className="text-lg! font-semibold text-stop">{l.batch}</Batch></span>
              <Split at={l.at} left={l.left} held />
              <span className="text-sm text-soft"><span className="text-ink">Listed {listMonth(l.match?.month)}.</span> <span className="line-clamp-2 md:inline">{l.match?.reason}</span></span>
              <span className="hidden text-soft md:block"><Next /></span></a></li>))}</ul>
        </section>
      ) : <p className="sheet mb-8 px-5 py-4">None of the batches you have received is on the {d.list.sample ? "sample list" : "failed list"} up to <b className="font-semibold">{d.list.up_to}</b>. <a href="#/recall" className="link ml-1">Get a newer list</a></p>}

      <div className="grid grid-cols-[minmax(0,1fr)] gap-x-10 gap-y-8 xl:grid-cols-[minmax(0,1.15fr)_minmax(0,1fr)]">
        <div className="min-w-0 space-y-8">
          <Section id="todo" title="Waiting for you" right={todo > 0 && <span className="text-soft">{todo}</span>}>
            {todo === 0 ? <p className="sheet px-5 py-4 text-soft">Nothing. Every bill is in stock and every close match is settled.</p> : (
              <ul className="sheet divide-y divide-rule">
                {d.drafts.map((b) => <li key={`b${b.id}`}><a href={`#/bill/${b.id}`} className="flex min-h-18 items-center gap-4 px-4 py-2.5 hover:bg-wash"><img src={b.small} alt="" className="h-13 w-16 rounded border border-line object-cover object-top" /><span className="min-w-0 flex-1"><span className="block font-medium">{b.distributor ?? "Distributor not read"}</span><span className="text-sm text-soft">Bill {b.bill_no ?? "without a number"}, {plural(b.rows, "row")}</span></span><b className="shrink-0 font-semibold">{b.open ? `${b.open} to check` : "Ready to save"}</b></a></li>)}
                {d.look.map((l) => <li key={`l${l.id}`}><a href={`#/lot/${l.id}`} className="flex min-h-18 items-center gap-4 px-5 py-2.5 hover:bg-wash"><span className="min-w-0 flex-1"><span className="block font-medium">{l.product}</span><span className="text-sm text-soft"><Batch className="text-ink">{l.batch}</Batch> is close to failed batch <span className="batch text-ink">{l.match?.failed_batch}</span></span></span><b className="shrink-0 font-semibold">Look at the pack</b></a></li>)}
              </ul>)}
          </Section>
          <Section id="latest" title="Latest in the register">
            <ol className="sheet divide-y divide-rule">{d.latest.map((x, i) => <li key={i}><a href={x.bill_id ? `#/bill/${x.bill_id}` : x.note_id ? `#/note/${x.note_id}` : `#/lot/${x.lot_id}`} className="grid min-h-14 grid-cols-[3.5rem_1fr_auto] items-center gap-x-3 px-5 py-2 hover:bg-wash"><Amount x={x} /><span className="min-w-0"><span className="block font-medium">{x.title}</span><span className="text-sm text-soft">{x.what === "bill" ? `Bill ${x.batch} received, ${plural(x.qty, "row")}` : x.what === "note" ? `Sent back on return note ${x.note_id}` : <>{x.what === "issue" ? "To" : "Back from"} {x.place}<span className="batch ml-3">{x.batch}</span></>}</span></span><span className="text-sm text-soft">{ago(x.at)}</span></a></li>)}</ol>
          </Section>
        </div>
        <Section id="expiring" title="Expires next" right={<a className="link inline-flex min-h-11 items-center text-sm" href="#/expiry">Plan returns</a>}>
          {d.expired > 0 && <p className="sheet mb-3 px-5 py-3"><b className="font-semibold">{plural(d.expired, "batch has", "batches have")} expired</b> and cannot be issued. <a className="link" href="#/expiry">Send back</a></p>}
          {d.expiring.length === 0 ? <p className="sheet px-5 py-4 text-soft">No batch in store has a printed expiry date.</p> : (
            <ul className="sheet divide-y divide-rule">{d.expiring.map((l, i) => { const first = d.expiring[i - 1]?.expiry !== l.expiry; return (
              <li key={l.id}><a href={`#/lot/${l.id}`} className="grid min-h-14 grid-cols-[6.5rem_1fr_auto] items-center gap-x-3 px-5 py-2 hover:bg-wash"><span className="text-sm">{first && <><b className="block text-base font-semibold">{month(l.expiry)}</b><span className="text-soft">{timeLeft(l.expiry)}</span></>}</span><span className="min-w-0"><span className="block font-medium">{l.product}</span><Batch className="text-soft">{l.batch}</Batch></span><span className="text-right"><b className="font-semibold">{l.left}</b><span className="block text-sm text-soft">in store</span></span></a></li>); })}</ul>)}
          <p className="mt-3 text-sm text-soft">Batches with no mark: {notListed(d.list).replace("Not", "not")}.</p>
        </Section>
      </div>
    </>
  );
}
const Amount = ({ x }: { x: Latest }) => x.what === "bill" ? <span className="text-green"><BillIcon /></span> : <span className="text-lg font-semibold">{x.what === "issue" || x.what === "note" ? "−" : "+"}{x.qty}<span className="sr-only"> packs</span></span>;
