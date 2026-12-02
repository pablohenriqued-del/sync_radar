import Constants from "expo-constants";

const BASE_URL = process.env.EXPO_PUBLIC_BACKEND_URL as string;

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE_URL}/api${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers || {}),
    },
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`${res.status}: ${text}`);
  }
  return res.json() as Promise<T>;
}

export type Track = {
  id: string;
  title: string;
  artist: string;
  year: number;
  duration_sec: number;
  genre: string;
  mood: string[];
  energy: number;
  bpm: number;
  key: string;
  composers: string[];
  publisher: string;
  has_samples: boolean;
  sample_info: string | null;
  clearance_status: "clear" | "pending" | "blocked";
  territories_available: string[];
  artwork_url: string;
  preview_url?: string;
  tiktok_score: number;
  reels_score: number;
  youtube_score: number;
  trending_delta: string;
  peak_moment_sec: number;
  description: string;
  base_price_brl: number;
  label?: string;
  tier?: "classic-br" | "hits-br" | "international" | "mid";
  brand_categories?: string[];
};

export type Briefing = {
  id: string;
  client: string;
  project: string;
  brief: string;
  budget_brl: number;
  media: string;
  territory: string;
  duration_months: number;
  exclusivity: string;
  status: "urgente" | "em-negociação" | "shortlist" | "fechado";
  matched_tracks: string[];
  created_at: string;
  tracks?: Track[];
};

export type VibeMatch = {
  track_id: string;
  confidence: number;
  reasons: string[];
  hook_moment_sec: number;
};

export type VibeSearchResponse = {
  brief: string;
  summary: string;
  matches: VibeMatch[];
};

export type Dashboard = {
  total_briefings: number;
  urgent: number;
  in_negotiation: number;
  won_this_week: number;
  pipeline_value_brl: number;
  catalog_size: number;
};

export type LicenseQuote = {
  track_id: string;
  base_price_brl: number;
  low_brl: number;
  mid_brl: number;
  high_brl: number;
  multiplier: number;
  breakdown: {
    territory: number;
    media: number;
    duration: number;
    exclusivity: number;
  };
};

export type SavedQuote = {
  id?: string;
  track_id: string;
  option_label: string;
  territory: string;
  media: string;
  duration_months: number;
  exclusivity: string;
  low_brl: number;
  mid_brl: number;
  high_brl: number;
  note?: string | null;
  saved_at?: string;
};

export type Deal = Briefing & {
  deadline?: string | null;
  saved_quotes?: SavedQuote[];
  generated_docs?: PitchPackageSnapshot[];
  updated_at?: string;
  sort_index?: number;
  custom?: boolean;
};

export type PitchPackageSnapshot = {
  id: string;
  track_id: string;
  track_title: string;
  track_artist: string;
  documents: PitchDocument[];
  generated_at: string;
};

export type PitchDocument = {
  kind?: "onepager" | "deal_brief" | "pitch_deck";
  title: string;
  sections: { label: string; value: string }[];
  download_url: string;
};

export type PitchPackage = {
  track_id: string;
  deal_id?: string | null;
  fee_mid_brl?: number;
  fee_low_brl?: number;
  fee_high_brl?: number;
  documents: PitchDocument[];
};

export type BrandCategory = {
  id: string;
  label: string;
  emoji: string;
  hint: string;
  track_count: number;
};

export type BrandDetail = BrandCategory & { tracks: Track[] };

export type PitchEmail = {
  subject: string;
  body: string;
  source: "llm" | "fallback";
};

export type ClearanceConflict = {
  territory: string;
  severity: "blocked" | "pending" | "warning";
  issue: string;
  expires: string | null;
};

export type ClearanceRow = {
  track: Track;
  sample_info: string | null;
  conflicts: ClearanceConflict[];
  enriched_status: "clear" | "pending" | "blocked";
};

export type ClearanceOverview = {
  flagged: ClearanceRow[];
  counts: {
    blocked: number;
    pending: number;
    warning: number;
    total_flagged: number;
  };
};

export type DealRoomAnalytics = {
  code: string;
  briefing_project?: string;
  briefing_client?: string;
  total_plays: number;
  total_votes: number;
  total_comments: number;
  winner: null | {
    track_id: string;
    title: string;
    artist: string;
    artwork_url: string;
    plays: number;
    votes_up: number;
    votes_down: number;
    comments_count: number;
    quote_mid: number;
    score: number;
  };
  leaderboard: DealRoomAnalytics["winner"][];
  activity: Array<{
    track_id: string;
    track_title: string;
    author: string;
    text: string;
    at: string;
  }>;
};

export type DealRoomTrack = {
  track_id: string;
  quote_low: number;
  quote_mid: number;
  quote_high: number;
  votes_up: number;
  votes_down: number;
  plays: number;
  comments: Array<{ author: string; text: string; at: string }>;
};

export type DealRoom = {
  code: string;
  briefing_id: string;
  briefing: Briefing;
  tracks: Track[];
  quotes: DealRoomTrack[];
  created_at: string;
};

export const api = {
  dashboard: () => req<Dashboard>("/dashboard"),
  tracks: (brand?: string) =>
    req<Track[]>(`/tracks${brand ? `?brand=${brand}` : ""}`),
  tracksMulti: (brands: string[], mode: "all" | "any" = "all") =>
    req<Track[]>(`/tracks?brands=${brands.join(",")}&mode=${mode}`),
  track: (id: string) => req<Track>(`/tracks/${id}`),
  trends: () => req<Track[]>("/trends"),
  briefings: () => req<Briefing[]>("/briefings"),
  briefing: (id: string) => req<Briefing>(`/briefings/${id}`),
  brands: () => req<BrandCategory[]>("/brands"),
  brand: (id: string) => req<BrandDetail>(`/brands/${id}`),
  vibeSearch: (brief: string) =>
    req<VibeSearchResponse>("/vibe-search", {
      method: "POST",
      body: JSON.stringify({ brief, max_results: 6 }),
    }),
  licenseQuote: (payload: {
    track_id: string;
    territory: string;
    media: string;
    duration_months: number;
    exclusivity: string;
  }) =>
    req<LicenseQuote>("/license/quote", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  pitchEmail: (payload: {
    track_id: string;
    agency: string;
    campaign: string;
    contact_first_name?: string;
  }) =>
    req<PitchEmail>("/pitch-email", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  clearance: () => req<ClearanceOverview>("/clearance"),
  branding: () => req<BrandSkin[]>("/branding"),
  covers: () => req<CoverImage[]>("/branding/covers"),
  createCustomBrand: (payload: {
    label: string;
    accent: string;
    tagline?: string;
    hero_image?: string;
  }) =>
    req<BrandSkin>("/branding/custom", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  deleteCustomBrand: (id: string) =>
    req<{ ok: boolean }>(`/branding/custom/${id}`, { method: "DELETE" }),

  // ---- Deals pipeline (pt-BR) ----
  deals: () => req<Deal[]>("/deals"),
  deal: (id: string) => req<Deal>(`/deals/${id}`),
  createDeal: (payload: {
    client: string;
    project: string;
    brief?: string;
    budget_brl?: number;
    media?: string;
    territory?: string;
    duration_months?: number;
    exclusivity?: string;
    status?: string;
    deadline?: string | null;
  }) =>
    req<Deal>("/deals", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  updateDeal: (
    id: string,
    payload: Partial<{
      client: string;
      project: string;
      brief: string;
      budget_brl: number;
      media: string;
      territory: string;
      duration_months: number;
      exclusivity: string;
      status: string;
      deadline: string | null;
    }>,
  ) =>
    req<Deal>(`/deals/${id}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),
  reorderDeal: (id: string, direction: "up" | "down") =>
    req<Deal>(`/deals/${id}/reorder`, {
      method: "POST",
      body: JSON.stringify({ direction }),
    }),
  reorderColumn: (status: string, ordered_ids: string[]) =>
    req<Deal[]>(`/deals/reorder-column`, {
      method: "POST",
      body: JSON.stringify({ status, ordered_ids }),
    }),
  dealDocs: (id: string) =>
    req<{ deal_id: string; packages: PitchPackageSnapshot[] }>(`/deals/${id}/docs`),
  addTrackToDeal: (deal_id: string, track_id: string) =>
    req<Deal>(`/deals/${deal_id}/tracks`, {
      method: "POST",
      body: JSON.stringify({ track_id }),
    }),
  removeTrackFromDeal: (deal_id: string, track_id: string) =>
    req<Deal>(`/deals/${deal_id}/tracks/${track_id}`, { method: "DELETE" }),
  saveQuoteToDeal: (deal_id: string, payload: SavedQuote) =>
    req<Deal>(`/deals/${deal_id}/quotes`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  deleteSavedQuote: (deal_id: string, quote_id: string) =>
    req<Deal>(`/deals/${deal_id}/quotes/${quote_id}`, { method: "DELETE" }),

  // ---- Pitch package (documentos executivos) ----
  pitchPackage: (payload: { track_id: string; deal_id?: string | null }) =>
    req<PitchPackage>("/pitch-package", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
};

export type BrandSkin = {
  id: string;
  label: string;
  tagline: string;
  accent: string;
  accent_soft: string;
  surface: string;
  hero_image: string;
  custom?: boolean;
};

export type CoverImage = {
  id: string;
  label: string;
  url: string;
};
