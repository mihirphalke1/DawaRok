import { useEffect, useRef, useState, type FormEvent, type ReactNode } from "react";
import { api, ApiError, count, listMonth, month, notListed, plural, rupees, type Bill as B, type Cell, type Doubt, type HeadField, type Outline, type Row, type Scan, type Values } from "./api";
import { Back, Next, Prev, ScanIcon, Tick } from "./icons";
import { PageImage } from "./PageImage";
import { Scanner } from "./Scan";
import { Compare, Loading, Over, Paper, Sure, type Ask } from "./ui";

const NAME: Record<Cell | HeadField, string> = { product: "Medicine", batch: "Batch number", expiry: "Expiry", qty: "Quantity", rate: "Rate", amount: "Amount",
  distributor: "Distributor", bill_no: "Bill number", bill_date: "Bill date", total: "Bill total" };
const CELLS: Cell[] = ["product", "batch", "expiry", "qty", "rate", "amount"];
const HEAD: HeadField[] = ["distributor", "bill_no", "bill_date", "total"];
const finePointer = () => matchMedia("(pointer: fine)").matches;
const packs = (q: string | null) => (q ?? "").split("+").reduce((s, x) => s + (Number(x.trim()) || 0), 0);

type Act = (path: string, method: string, body?: unknown) => Promise<boolean>;
type Focus = { row: number } | { head: true } | null;

export function Bill({ id, rowId }: { id: number; rowId?: number }) {
  const [bill, setBill] = useState<B | null>(null);
  const [ask, setAsk] = useState<Ask | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [busy, setBusy] = useState(false);
  const [at, setAt] = useState(0);
  const [focus, setFocus] = useState<Focus>(rowId ? { row: rowId } : null);
  const load = () => { setError(null); api<B>(`/bills/${id}`).then(setBill).catch(setError); };
  useEffect(() => { setFocus(rowId ? { row: rowId } : null); load(); }, [id, rowId]);
  // Patram reads the rows once more, enlarged, while the person already works. Its answer only adds questions, so nothing on screen is thrown away.
  const [again, setAgain] = useState(false), asked = useRef(0), open = useRef<string>(undefined);
  const lookAgain = () => {
    asked.current = id; setAgain(true);
    api<B>(`/bills/${id}/second`, "POST").then((b) => { if (asked.current === id) { const k = open.current; setBill(b); setAt(Math.max(0, b.doubts.findIndex((d) => d.key === k))); } }).catch((e) => { if (asked.current === id) setError(e as ApiError); }).finally(() => { if (asked.current === id) setAgain(false); });
  };
  useEffect(() => { if (bill?.id === id && bill.status === "draft" && bill.second === "waiting" && asked.current !== id) lookAgain(); }, [bill, id]);
  const panel = useRef<HTMLDivElement>(null);
  const [shown, setShown] = useState(0); // after an answer, bring the next question to the top of the screen
  const show = () => setShown((x) => x + 1);
  useEffect(() => { if (shown) panel.current?.scrollIntoView({ block: "start" }); }, [shown]);
  const act: Act = async (path, method, body) => {
    setBusy(true); setError(null);
    try { setBill(await api<B>(`/bills/${id}${path}`, method, body)); setFocus(null); dispatchEvent(new Event("changed")); return true; }
    catch (e) { setError(e as ApiError); return false; }
    finally { setBusy(false); show(); }
  };
  if (!bill) return error ? <div role="alert" className="note"><p>{error.message}</p><a className="link inline-flex min-h-11 items-center" href="#/bills">Back to bills</a></div> : <Loading what="Opening the bill" />;

  const saved = bill.status === "saved", n = bill.doubts.length, i = Math.min(at, Math.max(0, n - 1));
  const picked = focus && "row" in focus ? bill.rows.find((r) => r.id === focus.row) : undefined, details = !saved && !!focus && "head" in focus;
  const doubt = !saved && !focus ? bill.doubts[i] : undefined;
  open.current = doubt?.key;                                            // new questions must not move the person off the one they are answering
  const failed = bill.rows.filter((r) => r.list.status === "STOP"), all = bill.settled + n;
  const discard = async () => {
    try { await api(`/bills/${id}`, "DELETE"); dispatchEvent(new Event("changed")); location.hash = "/bills"; } catch (e) { setError(e as ApiError); }
  };
  const editing = !saved && (picked || details), paper = (o: Outline, f?: string[]) => <OnPaper bill={bill} outline={o} fields={f} />;
  return (
    <div>
      <Sure ask={ask} onClose={() => setAsk(null)} />
      <header className="mb-5 flex flex-wrap items-center justify-between gap-x-8 gap-y-3">
        <div className="flex min-w-0 items-start gap-3"><a href="#/bills" aria-label="Back to bills" className="btn mt-0.5 size-12 shrink-0 px-0"><Back /></a>
          <div className="min-w-0"><h1 className="text-xl font-semibold md:text-2xl">{bill.distributor ?? "Distributor not read"}</h1>
            <p className="mt-0.5 flex flex-wrap items-center gap-x-4 text-soft"><span>Bill {bill.bill_no ?? "number not read"}</span><span>{bill.bill_date ?? "Date not read"}</span><span>{rupees(bill.total) ?? "Total not read"}</span>
              {!saved && <button type="button" className="link -my-2 min-h-11" onClick={() => { setFocus({ head: true }); show(); }}>Edit details</button>}</p></div></div>
        {saved ? <p className="flex items-center gap-2 font-semibold text-green"><Tick />{plural(bill.rows.length, "row")} in stock<a className="link ml-2 inline-flex min-h-11 items-center" href="#/stock">Open stock</a></p>
          : all > 0 && <div className="w-full sm:w-64"><p className="flex justify-between text-sm"><span>{n ? `${n} left to check` : "All checked"}</span><span className="text-soft">{bill.settled} of {all}</span></p><div aria-hidden className="mt-1.5 flex h-2 gap-0.5">{Array.from({ length: all }, (_, k) => <span key={k} className={`flex-1 rounded-sm ${k < bill.settled ? "bg-green" : "bg-line"}`} />)}</div></div>}
      </header>
      {bill.source === "pretend" && <p className="mb-4 text-sm text-soft"><b className="font-semibold text-ink">Synthetic bill, pretend read.</b> Patram did not read this page. The mistakes were planted to test the checks.</p>}
      {bill.source === "patram" && bill.synthetic && <p className="mb-4 text-sm text-soft"><b className="font-semibold text-ink">Synthetic bill, read by Patram 1.5</b>{bill.seconds ? ` in ${Math.round(bill.seconds)} seconds` : ""}. This is its saved reply, unchanged.</p>}

      {!saved && again && <p role="status" className="mb-4 flex items-center gap-3 text-soft"><span aria-hidden className="size-2.5 shrink-0 animate-pulse rounded-full bg-green" />Patram is reading the rows again, enlarged. If anything differs, you will be asked. You can start now.</p>}
      {!saved && !again && (bill.second === "failed" || bill.second === "waiting") && <div role="status" className="note mb-4 flex flex-wrap items-center justify-between gap-x-6 gap-y-1"><p>The second look at the rows did not finish.</p><button type="button" className="link min-h-11" onClick={lookAgain}>Try again</button></div>}

      <div ref={panel} className="scroll-mt-20">
        {error && <div role="alert" className="note mb-4"><p>{error.message}</p>
          {error.code === "same_bill" && <button type="button" className="link min-h-11" onClick={() => void act("/save", "POST", { another_page: true, without_second: bill.second === "failed" || bill.second === "waiting" })}>This is another page of that bill. Save it</button>}</div>}
        {saved && picked && <Desk title={`Row ${picked.sr ?? ""}: ${picked.product}`} right={<button type="button" className="link min-h-11" onClick={() => setFocus(null)}>Close</button>}>{paper(picked.outline)}
          <div className="mt-4 flex flex-wrap items-center justify-between gap-3"><p>Batch <span className="batch font-semibold">{picked.batch || "not printed"}</span>. <b className="font-semibold">{picked.qty}</b> received on this bill.</p>{picked.lot_id && <a className="btn btn-main" href={`#/lot/${picked.lot_id}`}>Open the batch trail</a>}</div></Desk>}
        {editing && details && <Desk title="Bill details">{paper(null, ["distributor"])}<Cells fields={HEAD} start={bill} busy={busy} submit="Save changes" onSubmit={(v) => act("", "PATCH", v)}><button type="button" className="btn" onClick={() => setFocus(null)}>Cancel</button></Cells></Desk>}
        {editing && picked && <Desk title={`Row ${picked.sr ?? "without a number"}`}>{paper(picked.outline)}
          <Cells key={picked.id} fields={CELLS} start={picked} busy={busy} submit="Save changes" onSubmit={(v) => act(`/rows/${picked.id}`, "PATCH", v)}>
            <button type="button" className="btn" onClick={() => setFocus(null)}>Cancel</button>
            <button type="button" className="btn sm:ml-auto" disabled={busy} onClick={() => setAsk({ title: `Remove row ${bill.rows.indexOf(picked) + 1}?`, text: "It is taken off this bill and will not be added to stock.", yes: "Remove row", act: () => act(`/rows/${picked.id}`, "DELETE") })}>Remove row</button></Cells></Desk>}
        {doubt && <Question key={doubt.key + doubt.fields.map((f) => (bill.rows.find((r) => r.id === doubt.row_id) ?? bill)[f as Cell & HeadField]).join("|")} d={doubt} bill={bill} busy={busy} act={act} paper={paper(doubt.outline, doubt.fields)}
          place={n > 1 && <div className="flex shrink-0 items-center gap-1"><span aria-live="polite" className="mr-2 text-sm text-soft">{i + 1} of {n}</span>
            <button type="button" className="btn size-11 min-h-0 px-0" aria-label="Previous question" disabled={i === 0} onClick={() => { setAt(i - 1); show(); }}><Prev size={20} /></button>
            <button type="button" className="btn size-11 min-h-0 px-0" aria-label="Next question" disabled={i === n - 1} onClick={() => { setAt(i + 1); show(); }}><Next size={20} /></button></div>} />}
        {!saved && !focus && n === 0 && (
          <Desk title={again ? "Nothing to check so far" : bill.settled ? "Everything is checked" : "Nothing needs checking"}>
            <p>{plural(bill.rows.length, "row")}, {count(bill.rows.reduce((s, r) => s + packs(r.qty), 0))} packs{bill.total ? `, ${rupees(bill.total) ?? bill.total}` : ""}.</p>
            {failed.length > 0 && <p className="mt-3 rounded-lg bg-stopwash px-4 py-3 font-medium text-stop">{plural(failed.length, "row is", "rows are")} on the failed list and will be saved on hold.</p>}
            <button type="button" className="btn btn-main mt-4 min-h-14 w-full text-lg sm:w-auto sm:px-10" disabled={busy || again} onClick={() => void act("/save", "POST", { without_second: bill.second === "failed" || bill.second === "waiting" })}>{again ? "Waiting for the second look" : busy ? "Saving" : `Save ${plural(bill.rows.length, "row")} to stock${bill.second === "failed" || bill.second === "waiting" ? " without it" : ""}`}</button>
          </Desk>)}
      </div>

      <div className="mt-6 grid grid-cols-[minmax(0,1fr)] items-start gap-6 xl:grid-cols-[minmax(0,2.3fr)_minmax(0,1fr)] 2xl:grid-cols-[minmax(0,1.75fr)_minmax(0,1fr)]">
        <Rows bill={bill} now={picked?.id ?? doubt?.row_id ?? undefined} onPick={(r) => { setError(null); setFocus({ row: r.id }); show(); }} />
        <section aria-labelledby="page" className="xl:sticky xl:top-20"><h2 id="page" className="mb-2 text-lg font-semibold">The whole page</h2>
          <div className="h-[60vh] xl:h-[calc(100dvh-11rem)]"><PageImage src={bill.image} outline={picked ? picked.outline : doubt?.outline} label={`Photo of bill ${bill.bill_no ?? ""}`} /></div></section>
      </div>
      {!saved && <button type="button" className="mt-4 min-h-11 text-soft underline underline-offset-4 hover:text-ink" onClick={() => setAsk({ title: "Discard this bill?", text: "Your answers will be lost. Nothing has been added to stock.", yes: "Discard bill", act: discard })}>Discard this bill</button>}
    </div>
  );
}

/** The work surface: the paper on top, the answer under it. */
const Desk = ({ title, right, children }: { title: string; right?: ReactNode; children: ReactNode }) => (
  <section className="sheet border-ink/25 p-4 shadow-[0_10px_28px_-20px_rgb(20_24_26/0.5)] sm:p-5"><div className="mb-3 flex min-h-11 items-center justify-between gap-3"><h2 className="text-xl font-semibold">{title}</h2>{right}</div>{children}</section>
);

/** The part of the photo this question is about. A row has its own outline. The top of the page and the total sit outside the table. */
function OnPaper({ bill, outline, fields }: { bill: B; outline: Outline; fields?: string[] }) {
  if (outline) return <Paper key={fields?.[0]} src={bill.image} outline={outline} label="This row on the bill" from={!fields?.length || fields[0] === "product" ? 0 : fields[0] === "batch" || fields[0] === "expiry" ? 0.45 : 1} />;
  const ys = bill.rows.flatMap((r) => (r.outline ?? []).map((p) => p[1]));
  if (!ys.length || !fields?.length) return null;
  const top = Math.min(...ys), end = Math.max(...ys), step = (end - top) / bill.rows.length;
  if (fields[0] === "total") return <Paper src={bill.image} box={[0.02, Math.max(0, end - step * 0.2), 0.98, Math.min(1, end + step * 2.4)]} label="Below the table on the bill" />;
  if ((HEAD as string[]).includes(fields[0]!)) return <Paper src={bill.image} box={[0.02, 0, 0.98, Math.max(0.05, top - step * 1.1)]} label="The top of the bill" />;
  return null;
}

/** Inputs for the cells in question, with the rest of the row beside them. Enter submits. */
function Cells({ fields, start, rest, busy, submit, keep, first, onSubmit, children }: { fields: (Cell | HeadField)[]; start: Partial<Record<Cell | HeadField, string | null>>; rest?: Row; busy: boolean; submit: string; keep?: string; first?: boolean;
  onSubmit: (v: Values | null) => Promise<boolean>; children?: ReactNode }) {
  const [v, setV] = useState<Record<string, string>>(() => Object.fromEntries(fields.map((f) => [f, start[f] ?? ""])));
  const [scan, setScan] = useState(false);
  const [code, setCode] = useState<Scan | null>(null);
  const packable = fields.includes("batch") || fields.includes("expiry");
  // The code on the pack can answer for the batch and the expiry. It only fills the boxes. The person still saves.
  const fill = (s: Scan) => {
    setCode(s); setScan(false); if (!s.batch) return;
    const exp = s.expiry && `${s.expiry.slice(5)}/${s.expiry.slice(0, 4)}`;
    setV((o) => ({ ...o, ...(fields.includes("batch") && { batch: s.batch!.toUpperCase() }), ...(fields.includes("expiry") && exp && { expiry: exp }), ...(fields.includes("product") && !o.product && s.product && { product: s.product }) }));
  };
  const same = fields.every((f) => v[f] === (start[f] ?? "")), empty = fields.every((f) => !v[f]?.trim());
  const go = (e: FormEvent) => { e.preventDefault(); if (!same) void onSubmit(v); };
  const num = (s?: string) => (s && /^[\d,]+(\.\d+)?$/.test(s.trim()) ? Number(s.replaceAll(",", "")) : NaN);
  const product = num(v.qty?.split("+")[0]) * num(v.rate), all: (Cell | HeadField)[] = rest ? CELLS : fields, rowLike = all[0] === "product";
  const grid = rowLike ? "grid-cols-2 md:grid-cols-[2.4fr_1.5fr_1fr_.8fr_1fr_1.1fr]" : all.length > 1 ? "grid-cols-2 md:grid-cols-[2fr_1fr_1fr_1fr]" : "max-w-md";
  return (
    <form onSubmit={go} className="mt-4">
      <div className={`grid items-end gap-x-3 gap-y-3 ${grid}`}>{all.map((f) => fields.includes(f) ? (
        <label key={f} className={f === "product" || f === "distributor" || fields.length === 1 ? "col-span-full md:col-span-1" : ""}><span className="mb-1 block text-sm font-medium">{NAME[f]}</span>
          <input className={`field ${f === "batch" ? "font-mono text-lg uppercase" : ""} ${rest ? "border-2 border-green" : ""}`} value={v[f]} disabled={busy} autoFocus={first && f === fields[0] && finePointer()} onFocus={(e) => fields.length === 1 && e.target.select()}
            autoComplete="off" autoCapitalize={f === "batch" ? "characters" : "off"} spellCheck={false} inputMode={f === "rate" || f === "amount" || f === "total" ? "decimal" : undefined}
            onChange={(e) => setV({ ...v, [f]: f === "batch" ? e.target.value.toUpperCase() : e.target.value })} /></label>
      ) : <div key={f} className="hidden md:block"><span className="mb-1 block text-sm text-soft">{NAME[f]}</span><span className={`flex min-h-12 items-center border-b border-line leading-5 ${f === "batch" ? "font-mono" : ""}`}>{rest?.[f as Cell] || "Not read"}</span></div>)}</div>
      {fields.includes("qty") && Number.isFinite(product) && <p className="mt-2 text-soft">Quantity × rate = <b className="font-semibold text-ink">{product.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}</b></p>}
      <div className="mt-4 flex flex-wrap gap-2"><button className="btn btn-main" disabled={busy || empty || same}>{busy ? "Saving" : submit}</button>
        {keep && !empty && <button type="button" className="btn" disabled={busy} onClick={() => void onSubmit(null)}>{keep}</button>}{children}
        {packable && <button type="button" className="btn" disabled={busy} onClick={() => { setCode(null); setScan(true); }}><ScanIcon size={20} />Scan the pack</button>}</div>
      {code && <p role="status" className="mt-3 font-semibold">{code.batch ? <>The code on the pack says batch <span className="batch">{code.batch}</span>{code.expiry && `, expiry ${month(code.expiry)}`}{code.product && `, ${code.product}`}. {same ? "This is what was read." : "Check that it is the right pack, then save."}</> : code.problem}</p>}
      {scan && <Over title="Scan the pack" onClose={() => setScan(false)}><Scanner onCode={fill} /></Over>}
    </form>
  );
}

function Question({ d, bill, busy, act, place, paper }: { d: Doubt; bill: B; busy: boolean; act: Act; place: ReactNode; paper: ReactNode }) {
  const row = bill.rows.find((r) => r.id === d.row_id);
  const settle = (values: Values | null) => act("/settle", "POST", { key: d.key, values });
  const missing = d.grp.startsWith("missing:") ? d.grp.slice(8) : null;
  const what = d.grp === "qty" ? "quantity and price" : d.fields[0] ? NAME[d.fields[0]].toLowerCase() : { doc_type: "Kind of page", incomplete: "Rows may be missing", unseen: "Check the batch numbers" }[d.grp] ?? (missing ? "Missing row" : "Repeated number");
  const listed = row?.list.listed_as;
  const field = d.fields[0] as Cell | undefined, bigger = row && d.fields.length === 1 ? d.reasons.find((r) => r.kind === "closer")?.text.match(/“(.+)”/)?.[1] : undefined;      // what the enlarged rows say
  const plain = (label: string, main = true) => <button type="button" className={`btn ${main ? "btn-main" : ""}`} disabled={busy} onClick={() => void settle(null)}>{label}</button>;
  return (
    <Desk title={row ? `Row ${row.sr ?? ""}: ${what}` : what[0]!.toUpperCase() + what.slice(1)} right={place}>
      {row && d.grp !== "product" && <p className="-mt-2 mb-2 font-medium md:hidden">{row.product ?? "Medicine not read"}</p>}
      {d.reasons.map((r) => <p key={r.text} className="mb-3 max-w-3xl">{r.text}.</p>)}
      {d.grp === "unseen" ? <div className="h-[46vh]"><PageImage src={bill.image} outline={null} label="The whole bill, to compare the batch numbers" /></div> : paper}
      {bigger && d.grp === "batch" && row?.batch && <div className="mt-4"><Compare read={row.batch} listed={bigger} label="Enlarged" tone="text-ink" /></div>}
      {d.grp === "batch" && listed && row?.batch && <div className="mt-4"><Compare read={row.batch} listed={listed.batch} /></div>}
      {d.grp === "batch" && listed && <p className="text-soft">Failed list, {listMonth(listed.month)}: {listed.product}. {listed.why}</p>}
      {missing ? (
        <Cells fields={CELLS} start={{}} busy={busy} submit={`Add row ${missing}`} first onSubmit={(v) => act("/rows", "POST", { sr: missing, values: v })}>{plain("No row is missing", false)}</Cells>
      ) : d.fields.length ? (
        <Cells fields={d.fields} start={row ?? bill} rest={row} busy={busy} submit="Save change" keep={row?.changed.some((c) => d.fields.includes(c)) || row?.added ? "It is printed like this" : d.reasons.some((r) => r.kind === "seller") ? "Yes, this is the seller" : "Keep as read"} first onSubmit={settle}>
          {bigger && field && <button type="button" className="btn" disabled={busy} onClick={() => void settle({ [field]: bigger })}>Use {field === "product" ? "the enlarged reading" : <span className={field === "batch" ? "batch" : ""}>{bigger}</span>}</button>}
          {(d.grp === "batch" || d.grp === "expiry") && <button type="button" className="btn" disabled={busy} onClick={() => void settle({ [d.grp]: "" })}>Not printed</button>}
          {d.grp === "total" && !bill.total && plain("No total printed", false)}
        </Cells>
      ) : <div className="mt-4">{plain({ doc_type: "It is a purchase bill", incomplete: "All rows are here", unseen: "I have compared them all" }[d.grp] ?? "Both rows are correct")}</div>}
    </Desk>
  );
}

const COLS = "md:grid-cols-[1.6rem_minmax(0,1fr)_7.4rem_4.6rem_3rem_4.6rem_5.6rem]";
function Rows({ bill, now, onPick }: { bill: B; now?: number; onPick: (r: Row) => void }) {
  const ask = new Map<number, Set<string>>();
  for (const d of bill.doubts) if (d.row_id) ask.set(d.row_id, new Set([...(ask.get(d.row_id) ?? []), ...d.fields]));
  const cell = (r: Row, f: Cell, blank: string) => {
    const open = ask.get(r.id)?.has(f), value = r[f] === "" ? blank : r[f] ?? "Not read";
    return <span className={`${open ? "rounded-sm bg-wash font-semibold outline-2 outline-offset-3 outline-dashed outline-ink/70" : r[f] ? "" : "text-soft"} ${r.changed.includes(f) ? "font-semibold text-green" : ""}`}>{value}{open && <span className="sr-only"> (to check)</span>}</span>;
  };
  return (
    <section aria-labelledby="rows"><div className="mb-2 flex items-end justify-between gap-4"><h2 id="rows" className="text-lg font-semibold">{plural(bill.rows.length, "row")} read</h2>{bill.rows.some((r) => r.changed.length || r.added) && <p className="text-sm text-soft"><b className="font-semibold text-green">Green</b> was corrected by you</p>}</div>
      <div className="sheet overflow-hidden">
        <div aria-hidden className={`hidden gap-x-3 border-b border-line px-4 py-2 text-sm text-soft md:grid ${COLS}`}>{["", "Medicine", "Batch", "Expiry", "Qty", "Rate", "Amount"].map((h, i) => <span key={h + i} className={i > 3 ? "text-right" : ""}>{h}</span>)}</div>
        <ul className="divide-y divide-rule">{bill.rows.map((r) => {
          const stop = r.list.status === "STOP";
          return (
            <li key={r.id}><button type="button" aria-pressed={now === r.id} onClick={() => onPick(r)} className={`grid w-full grid-cols-[1.8rem_minmax(0,1fr)_auto] items-baseline gap-x-3 gap-y-0.5 px-4 py-2.5 text-left ${COLS} ${stop ? "bg-stopwash" : now === r.id ? "bg-wash" : "hover:bg-wash/60"} ${now === r.id ? "shadow-[inset_4px_0_0_var(--color-green)]" : ""}`}>
              <span className="text-soft">{r.sr}</span><span className="font-medium md:whitespace-normal">{cell(r, "product", "Not read")}</span>
              <span className="order-2 col-start-2 font-mono text-[0.94em] break-all md:order-none md:col-start-auto">{cell(r, "batch", "No batch")}<span className="ml-4 font-sans md:hidden">{cell(r, "expiry", "No expiry")}</span></span>
              <span className="hidden md:block">{cell(r, "expiry", "No expiry")}</span><span className="text-right font-semibold">{cell(r, "qty", "?")}</span>
              <span className="hidden text-right md:block">{cell(r, "rate", "")}</span><span className="hidden text-right md:block">{cell(r, "amount", "")}</span>
              {(stop || r.added) && <span className={`order-3 col-span-2 col-start-2 text-sm md:col-span-6 ${stop ? "font-medium text-stop" : "text-green"}`}>{stop ? `On the failed list, ${listMonth(r.list.listed_as?.month)}: ${r.list.listed_as?.why}` : "Added by you"}</span>}
            </button></li>);
        })}</ul>
      </div>
      <p className="mt-2 text-sm text-soft">Batches with no mark: {notListed(bill.list).replace("Not", "not")}.</p>
    </section>
  );
}
