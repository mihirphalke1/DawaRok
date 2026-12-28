import type { ReactNode } from "react";

const Icon = ({ children, size = 22 }: { children: ReactNode; size?: number }) => (
  <svg aria-hidden width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" className="shrink-0">{children}</svg>
);
type P = { size?: number };
/** One band leaving the store as two, one of them stopped by a bar. */
export const Mark = ({ size = 32 }: P) => (
  <svg aria-hidden width={size} height={size} viewBox="0 0 32 32" className="shrink-0"><rect width="32" height="32" rx="8" fill="#f5f4ee" /><path d="M5 12.5h7c5 0 5-4.500 10-4.500h5v5h-5c-4 0-4 3.500-7 3.500 3 0 3 3.500 6 3.500v4c-6 0-5-5.500-9-5.500H5z" fill="#0f4c3a" /><rect x="22" y="17.500" width="3.500" height="9" rx="1" fill="#14181a" /></svg>
);
export const TodayIcon = (p: P) => <Icon {...p}><path d="M4 7h16v13H4zM4 11h16M8.500 4v4M15.500 4v4" /></Icon>;
export const BillIcon = (p: P) => <Icon {...p}><path d="M6 3.500h12V21l-3-1.800L12 21l-3-1.800L6 21zM9.500 8h5M9.500 12h5" /></Icon>;
export const StockIcon = (p: P) => <Icon {...p}><path d="M3.500 4v16M20.500 4v16M3.500 11h17M3.500 19h17M7 11V6.500h4V11M13.500 11V8h3.500v3M7.500 19v-4.500H12V19" /></Icon>;
export const IssueIcon = (p: P) => <Icon {...p}><path d="M4 5v14M8.500 12H20M15.500 7.500 20 12l-4.500 4.500" /></Icon>;
export const RecallIcon = (p: P) => <Icon {...p}><path d="M4 9h7M4 15h7M20 9h-3M20 15h-3M14 4.500v15" /></Icon>;
export const Search = (p: P) => <Icon {...p}><circle cx="10.500" cy="10.500" r="6" /><path d="m15 15 5 5" /></Icon>;
export const Camera = (p: P) => <Icon {...p}><path d="M4 8h3.500L9 5.500h6L16.500 8H20v11H4z" /><circle cx="12" cy="13" r="3.300" /></Icon>;
export const Upload = (p: P) => <Icon {...p}><path d="M12 15.500V4.500M7.500 9 12 4.500 16.500 9M4.500 15v4.500h15V15" /></Icon>;
export const Back = (p: P) => <Icon {...p}><path d="M19 12H5M11 6l-6 6 6 6" /></Icon>;
export const Next = (p: P) => <Icon {...p}><path d="m9.500 6 6 6-6 6" /></Icon>;
export const Prev = (p: P) => <Icon {...p}><path d="m14.500 6-6 6 6 6" /></Icon>;
export const Close = (p: P) => <Icon {...p}><path d="m6.500 6.500 11 11M17.500 6.500l-11 11" /></Icon>;
export const ExpiryIcon = (p: P) => <Icon {...p}><path d="M20 11V7H4v13h7M4 11h16M8.500 4v4M15.500 4v4" /><circle cx="17" cy="17" r="4" /><path d="M17 15v2l1.300 1" /></Icon>;
export const ScanIcon = (p: P) => <Icon {...p}><path d="M4 8.500V4h4.500M15.500 4H20v4.500M20 15.500V20h-4.500M8.500 20H4v-4.500M7.500 12h9" /></Icon>;
export const Print = (p: P) => <Icon {...p}><path d="M7 9V4h10v5M7 17H4V9h16v8h-3M7 14h10v6H7z" /></Icon>;
export const Download = (p: P) => <Icon {...p}><path d="M12 4.500v11M7.500 11l4.500 4.500 4.500-4.500M4.500 15v4.500h15V15" /></Icon>;
export const Message = (p: P) => <Icon {...p}><path d="M4 5h16v11H11l-4.500 4v-4H4zM8 9h8M8 12h5" /></Icon>;
export const Tag = (p: P) => <Icon {...p}><path d="M4 4h8l8 8-8 8-8-8zM8 8h.01" /></Icon>;
export const Tick = (p: P) => <Icon {...p}><path d="m5 12.500 4.500 4.500L19 7.500" /></Icon>;
