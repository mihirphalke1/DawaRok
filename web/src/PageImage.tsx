import { useEffect, useRef, useState } from "react";
import type { Outline } from "./api";

/** The bill photo. When a row is in question, that row is outlined, the rest is dimmed, and the photo scrolls to it. */
export function PageImage({ src, outline, label }: { src: string; outline: Outline; label: string }) {
  const box = useRef<HTMLDivElement>(null);
  const [zoom, setZoom] = useState<number | null>(null);
  const [ready, setReady] = useState(false);
  const [bad, setBad] = useState(false);
  const z = zoom ?? 1;
  useEffect(() => { // small screens start enlarged enough to read
    const w = box.current?.clientWidth ?? 0;
    setZoom(w && w < 560 ? Math.min(3, 820 / w) : 1);
  }, []);
  const mid = outline ? outline.reduce((s, p) => s + p[1], 0) / outline.length : null;
  useEffect(() => {
    const b = box.current;
    if (b && ready && mid !== null) b.scrollTo({ top: mid * b.scrollHeight - b.clientHeight / 2 });
  }, [mid, ready, z]);
  const pts = outline?.map(([x, y]) => `${x * 100},${y * 100}`);
  const step = (d: number) => setZoom(Math.min(4, Math.max(1, z * d)));
  return (
    <figure className="relative h-full">
      <div ref={box} tabIndex={0} role="group" aria-label="Bill photo. Scroll to move around it" className="h-full overflow-auto rounded-md border border-line bg-[#e9e7e0]">
        {bad ? <p className="p-4">The photo could not be loaded. The values are still here.</p> : (
          <div className="relative" style={{ width: `${z * 100}%` }}>
            <img src={src} alt={label} onLoad={() => setReady(true)} onError={() => setBad(true)} className="block w-full" />
            {pts && (
              <svg aria-hidden viewBox="0 0 100 100" preserveAspectRatio="none" className="pointer-events-none absolute inset-0 h-full w-full">
                <path d={`M0,0H100V100H0Z M${pts.join("L")}Z`} fillRule="evenodd" fill="#16181a" fillOpacity="0.22" />
                <polygon points={pts.join(" ")} fill="none" stroke="var(--color-green)" strokeWidth="3" vectorEffect="non-scaling-stroke" />
              </svg>
            )}
          </div>
        )}
      </div>
      <div className="absolute right-2 bottom-2 flex gap-1">
        <button type="button" className="btn w-12 px-0 text-xl" aria-label="Zoom out" disabled={z <= 1} onClick={() => step(1 / 1.4)}>−</button>
        <button type="button" className="btn w-12 px-0 text-xl" aria-label="Zoom in" disabled={z >= 4} onClick={() => step(1.4)}>+</button>
      </div>
    </figure>
  );
}
