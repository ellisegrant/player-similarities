"use client";

import { useEffect, useMemo, useState } from "react";
import { api, type Player, type StabilityGroup, type ThresholdResponse } from "@/lib/api";
import BoxPlot from "@/components/BoxPlot";
import PlayerSearch from "@/components/PlayerSearch";
import ApiErrorBanner from "@/components/ApiErrorBanner";

const VARIANT_ORDER: { experiment: string; variant: string; label: string }[] = [
  { experiment: "6b_minutes_threshold", variant: "450min", label: "Threshold 450 min" },
  { experiment: "6b_minutes_threshold", variant: "600min", label: "Threshold 600 min" },
  { experiment: "6b_minutes_threshold", variant: "1200min", label: "Threshold 1200 min" },
  { experiment: "6b_minutes_threshold", variant: "1500min", label: "Threshold 1500 min" },
  { experiment: "6c_drop_feature_group", variant: "drop_passing", label: "Drop passing features" },
  { experiment: "6c_drop_feature_group", variant: "drop_defensive", label: "Drop defensive features" },
  { experiment: "6c_drop_feature_group", variant: "drop_attacking", label: "Drop attacking features" },
  { experiment: "6c_drop_feature_group", variant: "drop_other", label: "Drop other features" },
  { experiment: "6d_method_comparison", variant: "pca_euclidean_vs_cosine", label: "Switch method" },
];

export default function StabilityLabPage() {
  const [summary, setSummary] = useState<StabilityGroup[]>([]);
  const [players, setPlayers] = useState<Player[]>([]);
  const [selected, setSelected] = useState<Player | null>(null);
  const [threshold, setThreshold] = useState(900);
  const [result, setResult] = useState<ThresholdResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.stabilitySummary().then(setSummary).catch((err) => setError(String(err)));
    api.players().then(setPlayers).catch((err) => setError(String(err)));
  }, []);

  // Pool the 20 match-resampling repeats into one combined box, same as fig8.
  const resampleGroup = useMemo(() => {
    const rows = summary.filter((g) => g.experiment === "6a_resample_matches");
    if (rows.length === 0) return null;
    return {
      experiment: "6a_resample_matches",
      variant: "combined",
      min: Math.min(...rows.map((r) => r.min)),
      q1: rows.reduce((s, r) => s + r.q1, 0) / rows.length,
      median: rows.reduce((s, r) => s + r.median, 0) / rows.length,
      q3: rows.reduce((s, r) => s + r.q3, 0) / rows.length,
      max: Math.max(...rows.map((r) => r.max)),
      mean: rows.reduce((s, r) => s + r.mean, 0) / rows.length,
      n: rows.reduce((s, r) => s + r.n, 0),
    } as StabilityGroup;
  }, [summary]);

  const boxes = useMemo(() => {
    const out: { group: StabilityGroup; label: string }[] = [];
    if (resampleGroup) out.push({ group: resampleGroup, label: "Drop 20% of matches (x20)" });
    for (const v of VARIANT_ORDER) {
      const g = summary.find((s) => s.experiment === v.experiment && s.variant === v.variant);
      if (g) out.push({ group: g, label: v.label });
    }
    return out;
  }, [summary, resampleGroup]);

  useEffect(() => {
    const handle = setTimeout(() => {
      api.stabilityThreshold(threshold, selected?.playerId).then(setResult).catch((err) => setError(String(err)));
    }, 150);
    return () => clearTimeout(handle);
  }, [threshold, selected]);

  if (error) {
    return (
      <div className="space-y-4">
        <h2 className="text-lg font-semibold">Stability Lab</h2>
        <ApiErrorBanner error={error} />
      </div>
    );
  }

  return (
    <div className="space-y-8">
      <div>
        <h2 className="text-lg font-semibold">Stability Lab</h2>
        <p className="max-w-3xl text-sm text-slate-500">
          Step 6&apos;s core finding, from <code>data/processed/stability_results.csv</code>: how
          much does a player&apos;s top-10 change under four kinds of perturbation? 1.0 means the
          list is unchanged; 0.0 means it shares no players with the baseline.
        </p>
      </div>

      <div className="overflow-x-auto rounded-lg border border-slate-200 bg-white p-4 shadow-sm">
        {boxes.length > 0 ? (
          <BoxPlot groups={boxes} order={[]} />
        ) : (
          <p className="text-sm text-slate-400">Loading stability results...</p>
        )}
      </div>

      <div className="rounded-lg border border-slate-200 bg-white p-5 shadow-sm">
        <h3 className="mb-1 text-sm font-semibold uppercase tracking-wide text-slate-500">
          Live experiment: drag the minutes threshold
        </h3>
        <p className="mb-4 text-sm text-slate-500">
          This recomputes the real similarity model from scratch at whatever threshold you pick
          (not a precomputed lookup) and compares it back to the 900-minute baseline.
        </p>

        <div className="mb-4 max-w-sm">
          <PlayerSearch
            players={players}
            onSelect={setSelected}
            placeholder="Optional: inspect one player's list..."
          />
          {selected && <p className="mt-1 text-xs text-slate-500">Inspecting: {selected.name}</p>}
        </div>

        <div className="flex items-center gap-4">
          <input
            type="range"
            min={300}
            max={1800}
            step={50}
            value={threshold}
            onChange={(e) => setThreshold(Number(e.target.value))}
            className="w-full accent-emerald-600"
          />
          <span className="w-28 shrink-0 font-mono text-sm">{threshold} min</span>
        </div>

        {result && (
          <div className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-3">
            <Stat label="Players eligible" value={result.playersEligible} />
            <Stat label="Mean Jaccard vs. baseline" value={result.meanJaccard.toFixed(3)} />
            <Stat label="Comparable players" value={result.comparablePlayers} />
          </div>
        )}

        {result?.player && (
          <div className="mt-5 rounded-md bg-slate-50 p-4">
            <p className="text-sm font-medium">
              {selected?.name}&apos;s top-10 at {threshold} min (Jaccard {result.player.jaccard.toFixed(3)} vs. the
              900-min baseline):
            </p>
            <p className="mt-1 text-sm text-slate-600">{result.player.top10Names.join(", ")}</p>
          </div>
        )}
        {selected && result && !result.player && (
          <p className="mt-4 text-sm text-amber-600">
            {selected.name} does not qualify at a {threshold}-minute threshold.
          </p>
        )}
      </div>
    </div>
  );
}

function Stat({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="rounded-md bg-slate-50 p-3 text-center">
      <p className="text-xs uppercase tracking-wide text-slate-400">{label}</p>
      <p className="text-xl font-semibold text-slate-800">{value}</p>
    </div>
  );
}
