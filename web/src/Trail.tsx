import { useLayoutEffect, useRef, useState } from "react";
import type { Trail as T } from "./api";

const NODE = 8;

/** One batch drawn as bands: distributors, store, wards. Every band is exactly as thick as its quantity. */
export function TrailBands({ t, place, onPlace }: { t: T; place: number | null; onPlace: (id: number | null) => void }) {
  const box = useRef<HTMLDivElement>(null);
  const [w, setW] = useState(0);
  useLayoutEffect(() => {
    const o = new ResizeObserver(([e]) => e && setW(e.contentRect.width));
    if (box.current) o.observe(box.current);
    return () => o.disconnect();
  }, []);
  // On a wide screen names stand beside the bands. On a phone they sit above them.
  const wide = w >= 700, TOP = wide ? 52 : 22, thick = wide ? 250 : 170, k = thick / t.received, held = t.state === "held", gap = wide ? 10 : 14, label = wide ? 0 : 44;
  const gl = wide ? 216 : 0, gr = wide ? 236 : 0, x0 = gl, x1 = w - gr, mid = (x0 + x1) / 2 - NODE / 2, flat = wide ? 26 : Math.min(150, w * 0.3);
  const from = t.sources.map((s) => ({ id: `r${s.row_id}`, name: s.distributor, sub: `Bill ${s.bill_no}`, date: s.bill_date, qty: s.qty, href: `#/bill/${s.bill_id}/${s.row_id}` }));
  const to = [...t.places.filter((p) => p.net > 0).map((p) => ({ id: `p${p.id}`, name: p.name, qty: p.net, place: p.id as number | null })), ...(t.left > 0 ? [{ id: "left", name: "Still in store", qty: t.left, place: null }] : []), ...t.returned.map((r) => ({ id: `n${r.note_id}`, name: `Sent back to ${r.distributor}`, qty: r.qty, place: null, note: r.note_id }))] as { id: string; name: string; qty: number; place: number | null; note?: number }[];
  const slot = (q: number) => (wide ? Math.max(q * k, 54) : label + q * k), tall = (n: { qty: number }[]) => n.reduce((s, x) => s + slot(x.qty), 0) + gap * Math.max(0, n.length - 1);
  const body = Math.max(tall(from), tall(to), thick + (wide ? 0 : 56)), H = TOP + body + 6, storeTop = TOP + (body - thick) / 2;
  const lay = <N extends { qty: number }>(nodes: N[]) => {
    let y = TOP + (body - tall(nodes)) / 2, s = storeTop;
    return nodes.map((n) => { const h = n.qty * k, sl = slot(n.qty), r = { ...n, h, slot: sl, top: y, y: wide ? y + (sl - h) / 2 : y + label, store: s }; y += sl + gap; s += h; return r; });
  };
  const band = (a0: number, y0: number, a1: number, y1: number, h: number, left: boolean) => {
    const a = left ? a0 + flat : a0 + (wide ? 26 : 0), b = left ? a1 - (wide ? 26 : 0) : a1 - flat, c = (a + b) / 2;
    return `M${a0},${y0}H${a}C${c},${y0} ${c},${y1} ${b},${y1}H${a1}V${y1 + h}H${b}C${c},${y1 + h} ${c},${y0 + h} ${a},${y0 + h}H${a0}Z`;
  };
  const L = lay(from), R = lay(to);
  const tone = held ? { in: "#efcfcb", out: "#cf7a73", left: "#e6b3ae", node: "var(--color-stop)" } : { in: "#cfe0d6", out: "#7fae97", left: "#b4cfc0", node: "var(--color-green)" };
  const on = "outline-none transition-[filter] group-hover:brightness-93 group-focus-visible:stroke-ink group-focus-visible:stroke-2";
  const fade = (id: number | null) => (place !== null && place !== id ? 0.35 : 1);
  return (
    <div ref={box} className="relative" style={{ height: H }}>
      {w > 0 && <>
        <svg key={wide ? "w" : "n"} width={w} height={H} role="group" aria-label={`Trail of ${t.received} received`} className="flow block">
          {L.map((n) => <a key={n.id} href={n.href} aria-label={`${n.qty} from ${n.name}. Open ${n.sub}`} className="group outline-none"><path d={band(x0 + NODE, n.y, mid, n.store, n.h, true)} fill={tone.in} className={on} /><rect x={x0} y={n.y} width={NODE} height={n.h} fill={tone.node} /><rect x={0} y={n.top} width={wide ? gl : flat} height={n.slot} fill="transparent" /></a>)}
          {R.map((n) => {
            const shape = <><path d={band(mid + NODE, n.store, x1 - NODE, n.y, n.h, false)} fill={n.note ? "#d3cfc1" : n.place === null ? tone.left : tone.out} fillOpacity={fade(n.place)} className={n.place === null && !n.note ? "" : on} /><rect x={x1 - NODE} y={n.y} width={NODE} height={n.h} fill={n.note ? "var(--color-soft)" : tone.node} />{/* the name is tappable too, so a band of one pack can still be pressed */}<rect x={wide ? x1 : w - flat} y={n.top} width={wide ? gr : flat} height={n.slot} fill="transparent" /></>;
            if (n.note) return <a key={n.id} href={`#/note/${n.note}`} aria-label={`${n.qty} ${n.name}. Open return note ${n.note}`} className="group outline-none">{shape}</a>;
            if (n.place === null) return <g key={n.id} role="img" aria-label={`${n.qty} still in the store`}>{shape}</g>;
            const pick = () => onPlace(place === n.place ? null : n.place);
            return <g key={n.id} role="button" tabIndex={0} aria-pressed={place === n.place} aria-label={`${n.qty} at ${n.name}. Show its movements`} className="group cursor-pointer outline-none"
              onClick={pick} onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); pick(); } }}>{shape}</g>;
          })}
          <rect x={mid} y={storeTop} width={NODE} height={thick} fill="var(--color-ink)" />
        </svg>
        <div aria-hidden className="pointer-events-none absolute inset-0">
          <p className="absolute top-0 left-0 text-sm text-soft">Bought from</p><p className="absolute top-0 right-0 text-sm text-soft">Where it is now</p>
          {wide ? <p className="absolute text-center text-sm leading-5" style={{ top: storeTop - 44, left: mid - 70, width: 140 + NODE }}><b className="block font-semibold">Store</b>{t.received} received</p>
            : <p className="absolute text-sm font-semibold" style={{ top: storeTop + thick + 3, right: w - mid - NODE }}>Store</p>}
          {L.map((n) => wide
            ? <div key={n.id} className="absolute left-0 flex items-center justify-between gap-3 pr-3" style={{ top: n.top, height: n.slot, width: gl }}><span className="min-w-0"><span className="line-clamp-2 text-sm leading-[1.15rem] font-medium">{n.name}</span><span className="text-sm text-green underline decoration-green/35 underline-offset-3">{n.sub}</span><span className="block text-sm text-soft">{n.date}</span></span><b className="text-xl font-semibold">{n.qty}</b></div>
            : <p key={n.id} className="absolute left-0 flex items-end pb-1 text-sm leading-[1.1rem]" style={{ top: n.top, height: label, width: w * 0.4 }}><span className="line-clamp-2"><b className="font-semibold">{n.qty}</b> {n.name}</span></p>)}
          {R.map((n) => wide
            ? <div key={n.id} className="absolute right-0 flex items-center gap-3 pl-3" style={{ top: n.top, height: n.slot, width: gr, opacity: fade(n.place) }}><b className="min-w-10 text-right text-xl font-semibold">{n.qty}</b><span className={`line-clamp-2 min-w-0 leading-[1.2rem] ${n.place === null ? "text-soft" : "font-medium"}`}>{n.name}</span></div>
            : <p key={n.id} className="absolute right-0 flex items-end justify-end gap-1.5 pb-1 text-sm" style={{ top: n.top, height: label, width: w * 0.36, opacity: fade(n.place) }}><span className="line-clamp-2 text-right leading-[1.1rem]">{n.note ? "Sent back" : n.name}</span><b className="font-semibold">{n.qty}</b></p>)}
        </div>
      </>}
    </div>
  );
}
