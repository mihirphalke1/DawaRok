import { useEffect, useRef, useState, type ReactNode } from "react";
import { api, ApiError, count, listMonth, month, notListed, type Scan as S } from "./api";
import { Camera, ScanIcon, Upload } from "./icons";
import { Batch, Failed, Head } from "./ui";

/** The camera, or a photo where a live camera is not allowed. Calls back once with what the code says. */
export function Scanner({ onCode }: { onCode: (s: S) => void }) {
  const video = useRef<HTMLVideoElement>(null), over = useRef(false), send = useRef(onCode); send.current = onCode;
  const can = isSecureContext && !!navigator.mediaDevices?.getUserMedia;
  const [state, setState] = useState<"starting" | "live" | "off">(can ? "starting" : "off");
  const [note, setNote] = useState<string | null>(can ? null : "A live camera needs a secure (https) address. Take a photo of the code instead.");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const finish = async (text: string) => {
    over.current = true; setBusy(true); setError(null);
    try { send.current(await api<S>("/pack", "POST", { text: text.slice(0, 4000) })); } catch (e) { setError((e as ApiError).message); } finally { setBusy(false); }
  };
  useEffect(() => {
    if (!can) return;
    let stream: MediaStream | undefined, stop = false; over.current = false;
    const canvas = document.createElement("canvas"), pen = canvas.getContext("2d", { willReadFrequently: true })!;
    void (async () => {
      try {
        const [{ readCode }, s] = await Promise.all([import("./scanner"), navigator.mediaDevices.getUserMedia({ video: { facingMode: { ideal: "environment" }, width: { ideal: 1920 }, height: { ideal: 1080 } }, audio: false })]);
        stream = s; if (stop) return s.getTracks().forEach((t) => t.stop());
        const v = video.current!; v.srcObject = s; await v.play(); setState("live");
        for (let i = 0; !stop && !over.current; i++) {
          const w = v.videoWidth, h = v.videoHeight;
          if (w && h) { // only what is inside the frame on screen, at full sharpness, because pack codes are small
            const side = Math.round(Math.min(w, h) * 0.8); canvas.width = canvas.height = side; pen.drawImage(v, (w - side) / 2, (h - side) / 2, side, side, 0, 0, side, side);
            const text = await readCode(pen.getImageData(0, 0, side, side), i % 4 === 3);
            if (text && !stop) { navigator.vibrate?.(60); s.getTracks().forEach((t) => t.stop()); setState("off"); await finish(text); return; }
          }
          await new Promise((r) => setTimeout(r, 120));
        }
      } catch (e) {
        if (stop) return; const n = (e as Error).name; setState("off");
        setNote(n === "NotAllowedError" ? "The camera is not allowed for this app. Allow it in the browser's settings, or take a photo of the code." : n === "NotFoundError" ? "This device has no camera. Choose a photo of the code." : "The camera could not start. Take a photo of the code instead.");
      }
    })();
    return () => { stop = true; stream?.getTracks().forEach((t) => t.stop()); };
  }, []);
  const photo = async (f?: File) => {
    if (!f) return; setError(null); setBusy(true);
    try { const { readCode } = await import("./scanner"), text = await readCode(f, true); if (text) await finish(text); else setError("No code was found in this photo. Fill the picture with the code, in good light, and try again."); }
    catch { setError("This file is not a photo the app can open."); } finally { setBusy(false); }
  };
  return (
    <div>
      {can && state !== "off" && <div className="relative mb-4 aspect-square overflow-hidden rounded-xl bg-ink sm:aspect-[4/3]"><video ref={video} muted playsInline className="h-full w-full object-cover" />
        <span aria-hidden className="absolute top-1/2 left-1/2 aspect-square h-[72%] -translate-1/2 rounded-lg border-3 border-white shadow-[0_0_0_100vmax_rgb(20_24_26/0.45)]" />
        <p role="status" className="absolute inset-x-0 bottom-0 bg-ink/75 px-4 py-2 text-center text-white">{state === "starting" ? "Starting the camera" : "Hold the code inside the square"}</p></div>}
      {note && <p className="mb-4">{note}</p>}
      {error && <div className="mb-4"><Failed message={error} /></div>}
      <div className="flex flex-wrap gap-2">
        <label data-button className={`btn ${state === "off" ? "btn-main" : ""} has-focus-visible:outline-3 has-focus-visible:outline-offset-2 has-focus-visible:outline-green`}><Camera size={20} />{busy ? "Reading" : "Take a photo of the code"}<input type="file" accept="image/*" capture="environment" className="sr-only" disabled={busy} onChange={(e) => { void photo(e.target.files?.[0]); e.target.value = ""; }} /></label>
        <label data-button className="btn has-focus-visible:outline-3 has-focus-visible:outline-offset-2 has-focus-visible:outline-green"><Upload size={20} />Choose a photo<input type="file" accept="image/*" className="sr-only" disabled={busy} onChange={(e) => { void photo(e.target.files?.[0]); e.target.value = ""; }} /></label></div>
      <p className="mt-3 text-sm text-soft">Reads QR codes, Data Matrix codes and barcodes. The picture stays on this device, and web links in a code are never opened.</p>
    </div>
  );
}

/** Scan any pack and see what the register and the failed list say about it. */
export function Scan() {
  const [s, setS] = useState<S | null>(null);
  const [again, setAgain] = useState(0);
  const take = (r: S) => { if (r.lot_id) location.hash = `/lot/${r.lot_id}`; else { setS(r); scrollTo(0, 0); } }; // our own label opens its batch
  return (
    <div className="mx-auto max-w-3xl">
      <Head title={s ? "What the pack says" : "Scan a pack"} sub={s ? undefined : "Point at the QR code on a medicine pack, or at a label printed from this app."} />
      {s ? <><Result s={s} /><div className="mt-6 flex flex-wrap gap-2"><button type="button" className="btn btn-main" onClick={() => { setS(null); setAgain(again + 1); }}><ScanIcon size={20} />Scan another pack</button></div></> : <Scanner key={again} onCode={take} />}
    </div>
  );
}

const Fact = ({ name, children }: { name: string; children: ReactNode }) => <div className="grid grid-cols-[8rem_1fr] gap-x-4 py-2"><dt className="text-soft">{name}</dt><dd className="min-w-0 break-words">{children}</dd></div>;

function Result({ s }: { s: S }) {
  const held = s.lots.some((l) => l.state === "held"), stop = s.status === "STOP" || held, x = s.listed[0];
  return (
    <div className="space-y-5">
      {s.problem && <div role="status" className="note"><p className="text-lg font-semibold">{s.kind === "label" ? "Not a label from this register" : "No batch number from this code"}</p><p>{s.problem}</p></div>}
      {s.batch && <section aria-label="Failed list" className={`overflow-hidden rounded-xl border ${stop ? "border-stop/40 bg-stopwash" : "border-line bg-card"}`}>
        {stop && <h2 className="bg-stop px-5 py-2.5 text-xl font-semibold text-white">On the failed list. Do not use</h2>}
        <div className="px-5 py-4"><p className={`batch text-3xl! font-semibold ${stop ? "text-stop" : ""}`}>{s.batch}</p>
          {!stop && s.status === "CHECK" && <p className="mt-2 text-lg font-semibold">{s.reason}.</p>}
          {!stop && s.status === "NOT_LISTED" && <p className="mt-2 text-lg font-semibold">{notListed(s.list)}.</p>}
          {(stop || s.status === "CHECK") && s.listed.map((r) => <p key={r.batch + r.product} className="mt-2">Listed {listMonth(r.month)}: <b className="font-semibold">{r.product}</b>{r.maker && `, made by ${r.maker.replace(/\.$/, "")}`}. {r.reason}</p>)}
          {held && !x && <p className="mt-2">This batch is on hold in your register.</p>}
          {s.expired && <p className="mt-2 font-semibold">The code says this pack expired in {month(s.expiry!)}.</p>}</div></section>}
      {s.batch && <section aria-labelledby="yours"><h2 id="yours" className="mb-2 text-lg font-semibold">In your register</h2>
        {s.lots.length > 0 ? <ul className="sheet divide-y divide-rule overflow-hidden">{s.lots.map((l) => <li key={l.id}><a href={`#/lot/${l.id}`} className="grid min-h-16 grid-cols-[1fr_auto] items-center gap-x-4 px-5 py-3 hover:bg-wash"><span><span className="block font-medium">{l.product}</span><span className="text-sm text-soft"><Batch className="text-ink">{l.batch}</Batch><span className="ml-3">{month(l.expiry)}</span></span>{l.clash && <b className="block text-sm font-semibold">The expiry differs: the pack says {month(s.expiry!)}, the bill said {month(l.expiry)}.</b>}</span><span className="text-right text-sm text-soft"><b className="text-lg font-semibold text-ink">{count(l.left)}</b> in store{l.out > 0 && <span className="block">{count(l.out)} at wards</span>}</span></a></li>)}</ul>
          : <div className="sheet px-5 py-4"><p>This batch number was never received.</p>{s.near.length > 0 && <><p className="mt-2 text-soft">One character away, so one of the two may have been read wrongly:</p><ul>{s.near.map((l) => <li key={l.id}><a className="link inline-flex min-h-11 items-center" href={`#/lot/${l.id}`}><Batch>{l.batch}</Batch><span className="ml-3">{l.product}, {l.left} in store</span></a></li>)}</ul></>}</div>}</section>}
      <section aria-labelledby="code"><h2 id="code" className="mb-2 text-lg font-semibold">In the code</h2>
        <dl className="sheet divide-y divide-rule px-5 py-1">{s.product && <Fact name="Medicine">{s.product}</Fact>}{s.expiry && <Fact name="Expiry">{month(s.expiry)}</Fact>}{s.made && <Fact name="Made">{month(s.made)}</Fact>}{s.maker && <Fact name="Maker">{s.maker}</Fact>}{s.code && <Fact name="Product code"><span className="font-mono">{s.code}</span></Fact>}{s.serial && <Fact name="Pack number"><span className="font-mono">{s.serial}</span></Fact>}<Fact name="Exact text"><span className="font-mono text-sm break-all whitespace-pre-wrap">{s.text}</span></Fact></dl></section>
    </div>
  );
}
