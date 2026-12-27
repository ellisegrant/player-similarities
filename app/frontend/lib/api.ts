export const API_BASE = process.env.NEXT_PUBLIC_API_BASE ?? "http://localhost:8000";

export type Player = {
  playerId: number;
  name: string;
  team: string;
  minutesPlayed: number;
  role: string;
};

export type PlayerDetail = Player & {
  features: Record<string, number>;
};

export type SimilarResult = Player & {
  rank: number;
  score: number;
};

export type SimilarResponse = {
  method: string;
  scoreType: "similarity" | "distance";
  results: SimilarResult[];
};

export type FeatureComparison = {
  feature: string;
  label: string;
  valueA: number;
  valueB: number;
  zA: number;
  zB: number;
};

export type CompareResponse = {
  playerA: Player;
  playerB: Player;
  comparisons: FeatureComparison[];
};

export type PcaPoint = {
  playerId: number;
  name: string;
  team: string;
  x: number;
  y: number;
};

export type StabilityGroup = {
  experiment: string;
  variant: string;
  min: number;
  q1: number;
  median: number;
  q3: number;
  max: number;
  mean: number;
  n: number;
};

export type ThresholdResponse = {
  threshold: number;
  playersEligible: number;
  meanJaccard: number;
  comparablePlayers: number;
  player?: {
    playerId: number;
    jaccard: number;
    top10Names: string[];
  } | null;
};

export type Meta = {
  baselineMinMinutes: number;
  qualifyingPlayers: number;
  totalMidfielders: number;
  features: { column: string; label: string }[];
};

async function get<T>(path: string): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`);
  if (!res.ok) {
    throw new Error(`API error ${res.status} on ${path}`);
  }
  return res.json();
}

export const api = {
  players: () => get<Player[]>("/api/players"),
  playerDetail: (id: number) => get<PlayerDetail>(`/api/players/${id}`),
  similar: (id: number, method: "baseline" | "pca", n = 10) =>
    get<SimilarResponse>(`/api/players/${id}/similar?method=${method}&n=${n}`),
  compare: (a: number, b: number) => get<CompareResponse>(`/api/compare/${a}/${b}`),
  pca: () => get<PcaPoint[]>("/api/pca"),
  stabilitySummary: () => get<StabilityGroup[]>("/api/stability/summary"),
  stabilityThreshold: (value: number, playerId?: number) =>
    get<ThresholdResponse>(
      `/api/stability/threshold?value=${value}${playerId ? `&player_id=${playerId}` : ""}`
    ),
  meta: () => get<Meta>("/api/meta"),
};
