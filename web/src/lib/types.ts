export type Slot = "category" | "colour" | "size" | "brand" | "max_price";
export const SLOTS: Slot[] = ["category", "colour", "size", "brand", "max_price"];
export const SLOT_LABEL: Record<Slot, string> = {
  category: "Category",
  colour: "Colour",
  size: "Size",
  brand: "Brand",
  max_price: "Budget",
};

export type Filters = Record<Slot, string | number | null>;

export interface Mention {
  slot: Slot;
  value: string | number;
  tier: "A" | "B";
  start: number;
  end: number;
  text: string;
}

export interface Marker {
  start: number;
  end: number;
  text: string;
}

export interface Correction {
  slot: Slot;
  old: string | number;
  new: string | number;
  marker: string | null;
  at: number;
}

export interface CandidateRow {
  category: string;
  colour: string;
  size: string;
  brand: string;
  price: number;
}

export interface TraceStep {
  t: number;
  word: string;
  filters: Filters;
  count: number;
  confidence: number;
  hazards: string[];
  p_correction_ahead: number;
  action: "wait" | "commit" | "holding" | "certificate_failed";
  searches: number;
  mentions: Mention[];
  markers: Marker[];
  corrections: Correction[];
  pending: Partial<Record<Slot, string[] | null>>;
  candidates: { total: number; top: CandidateRow[] };
  commit: string | null;
}

export interface Product {
  product_id: string;
  title: string;
  brand: string;
  category: string;
  colour: string;
  size: string;
  price: number;
  description: string;
}

export interface SearchLogRow {
  at_word: number;
  query: string;
  filters: Record<string, string | number>;
  k: number;
  hits: number;
  phase: "live" | "finish";
}

export interface Trace {
  words: string[];
  policy: string;
  max_searches: number;
  steps: TraceStep[];
  committed: { product: Product; at: number; words_early: number } | null;
  final: Product | null;
  final_check: "verified" | "re-searched" | null;
  searches: number;
  search_log: SearchLogRow[];
  server_ms?: number;
}

export interface DevRequest {
  id: string;
  text: string;
  tags: string[];
  target: string;
  earliest: number;
  n: number;
  filters: Filters;
}

export type Policy = "best" | "strict" | "safe" | "eager" | "always" | "never";
