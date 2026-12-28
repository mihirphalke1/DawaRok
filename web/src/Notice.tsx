import { useEffect, useState } from "react";
import { api, ApiError, type Notice as N } from "./api";
import { Message } from "./icons";
import { Failed, Over } from "./ui";

/** A hold notice, written from the register. The person can change every word, and WhatsApp sends nothing until they press send there. */
export function Notice({ lot, onClose }: { lot: number; onClose: () => void }) {
  const [all, setAll] = useState<N[] | null>(null);
  const [to, setTo] = useState("");
  const [text, setText] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const pick = (n: N) => { setTo(n.id); setText(n.text); setCopied(false); };
  useEffect(() => { api<{ notices: N[] }>(`/lots/${lot}/notices`).then((r) => { setAll(r.notices); if (r.notices[0]) pick(r.notices[0]); }).catch((e: ApiError) => setError(e.message)); }, [lot]);
  const copy = async () => { try { await navigator.clipboard.writeText(text); setCopied(true); } catch { setError("The browser did not allow copying. Select the text and copy it yourself."); } };
  return (
    <Over title="Hold notice" onClose={onClose}>
      {error && <div className="mb-3"><Failed message={error} /></div>}
      {all && <>
        <fieldset><legend className="mb-1.5 text-sm font-medium">Who is it for?</legend><div className="flex flex-wrap gap-2">{all.map((n) => <button key={n.id} type="button" aria-pressed={to === n.id} onClick={() => pick(n)} className={`min-h-11 rounded-lg px-4 font-medium ${to === n.id ? "bg-ink text-white" : "border border-ink/20 bg-card hover:border-ink/60"}`}>{n.name}</button>)}</div></fieldset>
        <label className="mt-4 block"><span className="mb-1.5 block text-sm font-medium">Message. You can change it</span><textarea className="field min-h-72 py-2.5 leading-snug" value={text} onChange={(e) => { setText(e.target.value); setCopied(false); }} /></label>
        <div className="mt-4 flex flex-wrap gap-2"><a className={`btn btn-main ${text.trim() ? "" : "pointer-events-none opacity-45"}`} aria-disabled={!text.trim()} href={`https://wa.me/?text=${encodeURIComponent(text)}`} target="_blank" rel="noopener noreferrer"><Message size={20} />Open in WhatsApp</a><button type="button" className="btn" disabled={!text.trim()} onClick={() => void copy()}>{copied ? "Copied" : "Copy text"}</button></div>
        <p className="mt-3 text-sm text-soft">WhatsApp opens with this text. You choose the person or group there and press send. This app sends nothing by itself.</p></>}
    </Over>
  );
}
