import { StrictMode, useEffect, useState, type ReactNode } from "react";
import { createRoot } from "react-dom/client";
import { api, count, type Today as T } from "./api";
import { Bill } from "./Bill";
import { Bills } from "./Bills";
import { Expiry } from "./Expiry";
import { Find } from "./Find";
import { BillIcon, Camera, ExpiryIcon, IssueIcon, Mark, RecallIcon, ScanIcon, StockIcon, TodayIcon } from "./icons";
import "./index.css";
import { Install } from "./Install";
import { Issue } from "./Issue";
import { Label } from "./Label";
import { Lot } from "./Lot";
import { Note } from "./Note";
import { Recall } from "./Recall";
import { Scan } from "./Scan";
import { Stock } from "./Stock";
import { Today } from "./Today";

type Status = { patram: boolean; synthetic: boolean; demo: boolean };
const NAV = [["", "Today", TodayIcon], ["bills", "Bills", BillIcon], ["stock", "Stock", StockIcon], ["expiry", "Expiry", ExpiryIcon], ["issue", "Issue", IssueIcon], ["recall", "Recall", RecallIcon]] as const;

function App() {
  const [path, setPath] = useState(location.hash.slice(1) || "/");
  useEffect(() => { const f = () => { setPath(location.hash.slice(1) || "/"); scrollTo(0, 0); }; addEventListener("hashchange", f); return () => removeEventListener("hashchange", f); }, []);
  const [status, setStatus] = useState<Status | null>(null);
  const [day, setDay] = useState<T | null>(null);
  const [turn, setTurn] = useState(0); // counts in the menu follow every change, wherever it was made
  useEffect(() => { const f = () => setTurn((n) => n + 1); addEventListener("changed", f); return () => removeEventListener("changed", f); }, []);
  useEffect(() => { api<Status>("/status").then(setStatus).catch(() => {}); api<T>("/today").then(setDay).catch(() => {}); }, [path, turn]);
  const [, page = "", id, row] = path.split("/");
  const here = page === "bill" ? "bills" : page === "lot" || page === "label" ? "stock" : page === "note" ? "expiry" : page;
  const tab = here === "expiry" ? "stock" : here; // the phone has five tabs, and expiry sits under Stock there
  const waiting: Record<string, number> = { bills: day?.drafts.length ?? 0, recall: (day?.held.length ?? 0) + (day?.look.length ?? 0), expiry: day?.expired ?? 0 };
  const badge = (k: string, rail: boolean): ReactNode => waiting[k] ? <span className={`${rail ? "ml-auto" : k === "bills" ? "absolute -top-6 left-1/2 ml-3.5 ring-2 ring-card" : "absolute top-1 left-1/2 ml-1.5"} min-w-5 rounded-full px-1.5 text-center text-xs leading-5 font-semibold ${k === "recall" && day?.held.length ? "bg-stop text-white" : rail ? "bg-white/20" : "bg-ink text-white"}`}><span className="sr-only">, </span>{waiting[k]}<span className="sr-only"> waiting</span></span> : null;
  const again = () => void api("/demo/start-again", "POST").then(() => { location.hash = "/"; location.reload(); }).catch(() => {});
  const practice = status?.demo ? <p className="flex items-center justify-center gap-3 text-sm lg:block"><span className="lg:hidden">Public demo. Bills are synthetic.</span><span className="hidden lg:inline">Public demo with synthetic bills. This copy is only yours and is deleted after a day. </span><button type="button" className="min-h-9 shrink-0 font-semibold underline underline-offset-4 lg:min-h-0" onClick={again}>Start again</button></p>
    : status?.synthetic && <p className="text-sm">Practice store. All bills and stock are synthetic.</p>;
  return (
    <div className="lg:grid lg:grid-cols-[15rem_minmax(0,1fr)]">
      <aside className="on-rail sticky top-0 hidden h-dvh print:hidden! flex-col bg-rail px-3 py-4 text-white lg:flex">
        <a href="#/" className="flex items-center gap-3 rounded-lg px-2 py-1"><Mark size={36} /><span><span className="block text-lg leading-5 font-semibold">Dawa Rok</span><span className="text-sm text-white/70">Stock register</span></span></a>
        <a href="#/bills" className="mt-6 flex min-h-12 items-center justify-center gap-2 rounded-lg bg-paper font-semibold text-green hover:bg-white"><Camera size={20} />Add a bill</a>
        <nav aria-label="Main" className="mt-5 space-y-1">{NAV.map(([k, label, I]) => <a key={k} href={`#/${k}`} aria-current={here === k ? "page" : undefined} className={`flex min-h-11 items-center gap-3 rounded-lg px-3 font-medium ${here === k ? "bg-white/14 text-white" : "text-white/75 hover:bg-white/8 hover:text-white"}`}><I size={20} />{label}{badge(k, true)}</a>)}</nav>
        <div className="mt-auto space-y-3 px-3 text-white/75">
          <Install className="text-white hover:underline" />
          {day && <a href="#/recall" className="block text-sm hover:text-white">{day.list.sample ? "Sample failed list" : "Failed list"} up to <b className="font-semibold text-white">{day.list.up_to}</b><br />{count(day.list.batches)} batches</a>}
          {practice && <div className="border-t border-white/20 pt-3">{practice}</div>}
        </div>
      </aside>
      <div className={`min-w-0 lg:pb-10 ${page === "bill" ? "pb-8" : "pb-28"}`}>
        {practice && <div className="border-b border-line bg-wash px-4 py-1 text-center lg:hidden print:hidden">{practice}</div>}
        <div className="sticky top-0 z-30 print:hidden flex items-center gap-3 border-b border-line bg-paper px-4 py-2 lg:px-8"><a href="#/" aria-label="Dawa Rok, today" className="lg:hidden"><span className="block rounded-lg border border-line"><Mark size={40} /></span></a><Find /><a href="#/scan" aria-label="Scan a pack" aria-current={page === "scan" ? "page" : undefined} className="btn shrink-0 px-0 max-md:size-12 md:px-4"><ScanIcon size={22} /><span className="max-md:hidden">Scan a pack</span></a></div>
        <main className="mx-auto max-w-[84rem] px-4 pt-5 print:max-w-none print:p-0! lg:px-8 lg:pt-7">
          {page === "" ? <><Today /><Install className="link lg:hidden" /></> : page === "stock" ? <Stock /> : page === "issue" ? <Issue key={id} lotId={Number(id) || undefined} /> : page === "recall" ? <Recall demo={!!status?.demo} /> : page === "expiry" ? <Expiry /> : page === "scan" ? <Scan /> : page === "note" && Number(id) ? <Note key={id} id={Number(id)} /> : page === "label" && Number(id) ? <Label key={id} id={Number(id)} /> : page === "lot" && Number(id) ? <Lot key={id} id={Number(id)} printed={row} /> : page === "bill" && Number(id) ? <Bill key={id} id={Number(id)} rowId={Number(row) || undefined} /> : <Bills />}
        </main>
      </div>
      {/* checking a bill takes the whole phone screen */}
      <nav aria-label="Main" hidden={page === "bill"} className="print:hidden! fixed inset-x-0 bottom-0 z-30 grid grid-cols-5 border-t border-line bg-card pb-[env(safe-area-inset-bottom)] lg:hidden [&[hidden]]:hidden">
        {NAV.filter(([k]) => k !== "expiry").map(([k, label, I]) => k === "bills"
          ? <a key={k} href="#/bills" aria-current={tab === k ? "page" : undefined} className="relative order-3 flex min-h-16 flex-col items-center justify-center gap-0.5 text-sm font-semibold text-green"><span className="-mt-6 grid size-14 place-items-center rounded-full border-4 border-card bg-green text-white"><Camera size={24} /></span>Bills{badge(k, false)}</a>
          : <a key={k} href={`#/${k}`} aria-current={tab === k ? "page" : undefined} className={`relative flex min-h-16 flex-col items-center justify-center gap-0.5 text-sm font-medium ${{ "": "order-1", stock: "order-2", issue: "order-4", recall: "order-5", expiry: "" }[k]} ${tab === k ? "text-green" : "text-soft"}`}><I size={24} />{label}{badge(k, false)}</a>)}
      </nav>
    </div>
  );
}
if (import.meta.env.PROD && "serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js").catch(() => {}); // only a secure address allows it
createRoot(document.getElementById("root")!).render(<StrictMode><App /></StrictMode>);
