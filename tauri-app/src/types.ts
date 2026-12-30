export type ThemeMode = "dark" | "light";

export interface Category {
  id: string;
  name: string;
  sort_order: number;
  item_count: number;
}

export interface Counts {
  total: number;
  favorites: number;
  uncategorized: number;
}

export interface ItemSummary {
  id: string;
  title: string;
  category_id: string | null;
  category_name: string | null;
  url: string;
  account: string;
  is_favorite: boolean;
  updated_at: string;
}

export interface ItemDetail extends ItemSummary {
  password: string;
  notes: string;
  created_at: string;
}

export interface ItemFormInput {
  title: string;
  category_id: string | null;
  url: string;
  account: string;
  password: string;
  notes: string;
  is_favorite: boolean;
}

export interface Strength {
  score: number;
  label: string;
  color: string;
}

export interface AuditProblem {
  id: string;
  title: string;
  category_name: string | null;
  score: number;
  label: string;
  issues: string[];
  reuse_count: number | null;
}

export interface AuditReport {
  total: number;
  problems: AuditProblem[];
  weak: number;
  reused: number;
  empty: number;
}

export interface UpdateInfo {
  current_version: string;
  latest_version: string;
  tag_name: string;
  notes: string;
  html_url: string | null;
  has_update: boolean;
  asset_size: number;
  can_hot_swap: boolean;
  writable_reason: string | null;
  asset_kind: string;
}

export interface GeneratorPrefs {
  length: number;
  use_upper: boolean;
  use_lower: boolean;
  use_digits: boolean;
  use_symbols: boolean;
  exclude_ambiguous: boolean;
}

export type DialogMode = "confirm" | "alert" | "prompt";

export interface ConfirmDialogState {
  open: boolean;
  mode: DialogMode;
  title: string;
  message: string;
  detail?: string;
  confirmText: string;
  cancelText: string;
  danger?: boolean;
  tone?: "info" | "success" | "warning" | "danger";
  inputValue: string;
  inputPlaceholder?: string;
}
