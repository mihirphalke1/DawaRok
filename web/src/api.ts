export type Cell = "product" | "batch" | "expiry" | "qty" | "rate" | "amount";
export type HeadField = "distributor" | "bill_no" | "bill_date" | "total";
export type Outline = [number, number][] | null | undefined;
export type ListInfo = { sample: boolean; batches: number; since: string | null; up_to: string | null; gaps: string[]; loaded_at: string | null };
export type Listed = { product: string; batch: string; month: string; why: string } | null;
export type Row = { id: number; lot_id: number | null; sr: string | null; added: boolean; changed: Cell[]; outline: Outline;
  list: { status: "STOP" | "CHECK" | "UNREAD" | "NOT_LISTED"; reason: string; listed_as: Listed } } & Record<Cell, string | null>;
export type Doubt = { key: string; row_id: number | null; sr: string | null; grp: string; fields: (Cell | HeadField)[]; reasons: { kind: string; text: string }[]; outline: Outline };
export type Bill = { id: number; status: "draft" | "saved"; source: "patram" | "pretend"; second: "none" | "waiting" | "done" | "failed"; seconds: number | null; synthetic: boolean; image: string; already?: boolean;
  rows: Row[]; doubts: Doubt[]; settled: number; list: ListInfo; saved_at: string | null } & Record<HeadField, string | null>;
export type BillLine = { id: number; status: "draft" | "saved"; distributor: string | null; bill_no: string | null; bill_date: string | null; total: string | null; synthetic: number; source: string; rows: number; open: number; small: string; saved_at: string | null };
export type Match = { id: number; lot_id: number; failed_batch: string; kind: "failed" | "close"; why: string; product: string; maker: string; month: string; reason: string;
  decision: "open" | "hold" | "not_same"; decided_by: "app" | "person" | null; note: string | null; found_at: string; decided_at: string | null };
export type Source = { bill_id: number; bill_no: string; bill_date: string; row_id: number; qty: number; distributor: string; distributor_id: number; image?: string; outline?: Outline };
export type At = { id: number; name: string; qty: number };
export type Lot = { id: number; product: string; batch: string; expiry: string; expired: boolean; state: "held" | "look" | null; left: number; received: number; out: number; sent: number; at: At[]; sources: Source[]; match: Match | null; cleared: string | null };
export type Place = { id: number; name: string; issued: number; returned: number; net: number };
export type Move = { id: number; kind: "receive" | "issue" | "return" | "sent" | "refused"; note_id: number | null; qty: number; created_at: string; place_id: number | null; place: string | null; bill_id: number | null; bill_no: string | null; row_id: number | null; distributor: string | null };
export type Trail = Lot & { places: Place[]; returned: { note_id: number; distributor: string; qty: number }[]; moves: Move[]; matches: Match[]; list: ListInfo };
export type StockResult = { lots: Lot[]; total: number; finished: number; list: ListInfo; distributors: { id: number; name: string }[] };
export type LoadResult = { added: number; rechecked: number; failed: number; close: number; list: ListInfo };
export type Job = { running: boolean; done?: number; total?: number; error?: string; result?: LoadResult | null; missed?: string[] };
export type RecallMatch = Match & { lot: Pick<Lot, "id" | "product" | "batch" | "expiry" | "left" | "received" | "out" | "sent" | "state" | "at">; from: string[] };
export type Overview = { list: ListInfo; matches: RecallMatch[]; lots: number; job: Job };
export type Latest = { note_id?: number; what: "issue" | "return" | "bill" | "note"; at: string; qty: number; title: string; batch: string | null; place: string | null; lot_id?: number; bill_id?: number };
export type Today = { held: Lot[]; look: Lot[]; drafts: BillLine[]; expired: number; expiring: Lot[]; latest: Latest[]; list: ListInfo; bills: number; totals: { packs: number; batches: number; medicines: number; at_wards: number } };
export type Listed1 = { batch: string; product: string; maker: string; month: string; reason: string; exact: boolean };
export type Found = { lots: Lot[]; more: number; listed: Listed1[]; list: ListInfo; batch_like: boolean };
export type ExpiryLot = Pick<Lot, "id" | "product" | "batch" | "expiry" | "expired" | "state" | "left" | "out" | "at"> & { can: number; on_note: number; bill_id: number; bill_no: string; row_id: number; rate: string | null; worth: string | null };
export type Group = { id: number; name: string; lots: ExpiryLot[]; packs: number; expired: number; worth: string | null; unpriced: number; draft: number | null };
export type NoteLine1 = { id: number; status: "draft" | "sent"; distributor: string; created_at: string; sent_at: string | null; lines: number; packs: number; refused: number };
export type ExpiryView = { months: number; until: string; batches: number; no_expiry: number; groups: Group[]; notes: NoteLine1[]; list: ListInfo };
export type NoteLine = { lot_id: number; product: string; batch: string; expiry: string; state: Lot["state"]; qty: number; reason: string; rate: string | null; worth: string | null; bill_id: number; bill_no: string; bill_date: string; row_id: number; out: number; can: number | null; short: boolean; refused: boolean };
export type Note = { id: number; distributor_id: number; distributor: string; status: "draft" | "sent"; from_name: string; remarks: string; created_at: string; sent_at: string | null; packs: number; worth: string | null; unpriced: number; synthetic: boolean; lines: NoteLine[];
  more: { id: number; product: string; batch: string; expiry: string; state: Lot["state"]; can: number; why: string }[] };
export type Scan = { kind: "label" | "gs1" | "text" | "link" | "product_code" | "unknown"; product: string | null; batch: string | null; key: string; expiry: string | null; made: string | null; maker: string | null; code: string | null; serial: string | null; problem: string | null; text: string; lot_id: number | null;
  lots: (Lot & { clash?: boolean })[]; near: Lot[]; status: "STOP" | "CHECK" | "UNREAD" | "NOT_LISTED" | null; reason: string | null; listed: { batch: string; product: string; maker: string; month: string; reason: string }[]; expired: boolean; list: ListInfo };
export type Label = { url: string; svg: string; lot: Lot; practice: boolean; list: ListInfo };
export type Notice = { id: string; name: string; text: string };
export type Values = Record<string, string | null>;

export class ApiError extends Error { constructor(message: string, public code: string) { super(message); } }

export async function api<T>(path: string, method = "GET", body?: unknown): Promise<T> {
  let r: Response;
  try {
    r = await fetch("/api" + path, { method, ...(body instanceof FormData ? { body } : body !== undefined ? { body: JSON.stringify(body), headers: { "Content-Type": "application/json" } } : {}) });
  } catch { throw new ApiError("The app cannot reach its server. Check the connection and try again.", "offline"); }
  if (r.status === 204) return undefined as T;
  const d = await r.json().catch(() => null);
  if (!r.ok || !d) throw new ApiError(d?.message ?? "Something went wrong on the server. Nothing was saved.", d?.code ?? "server");
  return d as T;
}

const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
export const month = (ym: string) => (ym ? `${MON[+ym.slice(5) - 1]} ${ym.slice(0, 4)}` : "Not printed");
export const listMonth = (m = "") => m.replace(/^([A-Z])([A-Z]{2})-/, (_, a: string, b: string) => `${a}${b.toLowerCase()} `);
export const notListed = (l: ListInfo) => `Not on the ${l.sample ? "sample list" : "list"} up to ${l.up_to ?? "an unknown month"}`;
export const plural = (n: number, one: string, many = one + "s") => `${n} ${n === 1 ? one : many}`;
export const when = (utc: string) => new Date(utc.replace(" ", "T") + "Z").toLocaleString("en-IN", { day: "numeric", month: "short", year: "numeric", hour: "numeric", minute: "2-digit" });
export const day = (utc: string) => new Date(utc.replace(" ", "T") + "Z").toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" });

/** The same request sent twice (a double tap, or a retry after a lost connection) carries the same id, so the server counts it once. */
const ids = new Map<string, string>();
export function requestId(what: string) {
  if (!ids.has(what)) ids.set(what, [...crypto.getRandomValues(new Uint8Array(16))].map((b) => b.toString(16).padStart(2, "0")).join(""));
  return ids.get(what)!;
}
export const requestDone = (what: string) => ids.delete(what);

export const count = (n: number) => n.toLocaleString("en-IN");
export const rupees = (s: string | null) => { const n = Number((s ?? "").replace(/[^\d.]/g, "")); return s && n ? "₹" + n.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : null; };
/** How long a batch can still be used. It is good to the end of the printed month. */
export function timeLeft(ym: string) {
  if (!ym) return "";
  const now = new Date(), n = (+ym.slice(0, 4) - now.getFullYear()) * 12 + (+ym.slice(5) - 1 - now.getMonth());
  return n < 0 ? "Expired" : n === 0 ? "This month" : n === 1 ? "Next month" : n < 24 ? `In ${n} months` : `In ${Math.floor(n / 12)} years`;
}
export const ago = (utc: string) => {
  const d = new Date(utc.replace(" ", "T") + "Z"), t = new Date(), days = Math.round((new Date(t.toDateString()).getTime() - new Date(d.toDateString()).getTime()) / 864e5);
  const time = d.toLocaleTimeString("en-IN", { hour: "numeric", minute: "2-digit" });
  return days === 0 ? time : days === 1 ? `Yesterday, ${time}` : day(utc);
};
