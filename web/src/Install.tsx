import { useEffect, useState } from "react";

type Ask = Event & { prompt: () => Promise<void> };
let kept: Ask | null = null; // the browser offers this once, sometimes before the screen is drawn
addEventListener("beforeinstallprompt", (e) => { e.preventDefault(); kept = e as Ask; dispatchEvent(new Event("can-install")); });
addEventListener("appinstalled", () => { kept = null; dispatchEvent(new Event("can-install")); });
const apple = /iPhone|iPad/.test(navigator.userAgent), inside = matchMedia("(display-mode: standalone)").matches || (navigator as { standalone?: boolean }).standalone === true;

/** Shown only when this browser can really install the app. */
export function Install({ className }: { className: string }) {
  const [ask, setAsk] = useState(kept);
  useEffect(() => { const f = () => setAsk(kept); addEventListener("can-install", f); return () => removeEventListener("can-install", f); }, []);
  if (ask) return <button type="button" className={`min-h-11 text-left font-medium ${className}`} onClick={() => void ask.prompt()}>Install on this device</button>;
  return apple && !inside ? <p className="mt-8 text-sm text-soft lg:hidden">To keep Dawa Rok on your home screen, tap Share, then Add to Home Screen.</p> : null;
}
