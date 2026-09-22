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
  tiktok_score: number;
  reels_score: number;
  youtube_score: number;
  trending_delta: string;
  peak_moment_sec: number;
  description: string;
  base_price_usd: number;
  brand_categories?: string[];
};

export type Briefing = {
  id: string;
  client: string;
  project: string;
  brief: string;
  budget_usd: number;
  media: string;
  territory: string;
  duration_months: number;
  exclusivity: string;
  status: "urgent" | "in-negotiation" | "shortlisted" | "closed-won";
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
  pipeline_value_usd: number;
  catalog_size: number;
};

export type LicenseQuote = {
  track_id: string;
  base_price_usd: number;
  low_usd: number;
  mid_usd: number;
  high_usd: number;
  multiplier: number;
  breakdown: {
    territory: number;
    media: number;
    duration: number;
    exclusivity: number;
  };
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

export type DealRoomTrack = {
  track_id: string;
  quote_low: number;
  quote_mid: number;
  quote_high: number;
  votes_up: number;
  votes_down: number;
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
  createDealRoom: (payload: { briefing_id: string; track_ids: string[] }) =>
    req<DealRoom>("/deal-rooms", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  dealRoom: (code: string) => req<DealRoom>(`/deal-rooms/${code}`),
  voteDealRoom: (code: string, track_id: string, vote: "up" | "down") =>
    req<DealRoom>(`/deal-rooms/${code}/vote`, {
      method: "POST",
      body: JSON.stringify({ track_id, vote }),
    }),
};
