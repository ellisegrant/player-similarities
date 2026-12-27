"use client";

import { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { api, type Player, type SimilarResponse, type CompareResponse } from "@/lib/api";
import PlayerSearch from "@/components/PlayerSearch";
import CompareChart from "@/components/CompareChart";
import ApiErrorBanner from "@/components/ApiErrorBanner";

export default function ExplorerPage() {
  return (
    <Suspense fallback={<p className="text-sm text-slate-400">Loading...</p>}>
      <ExplorerPageInner />
    </Suspense>
  );
}

function ExplorerPageInner() {
  const searchParams = useSearchParams();
  const [players, setPlayers] = useState<Player[]>([]);
  const [selected, setSelected] = useState<Player | null>(null);
  const [method, setMethod] = useState<"baseline" | "pca">("baseline");
  const [similar, setSimilar] = useState<SimilarResponse | null>(null);
  const [compareTarget, setCompareTarget] = useState<Player | null>(null);
  const [compareData, setCompareData] = useState<CompareResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .players()
      .then((data) => {
        setPlayers(data);
        // Arriving from the Similarity Map with ?player=ID selects that
        // player; otherwise default to a recognisable one so the page isn't
        // empty on first load.
        const fromUrl = searchParams.get("player");
        const preselected = fromUrl ? data.find((p) => p.playerId === Number(fromUrl)) : null;
        setSelected(preselected ?? data.find((p) => p.name === "C. Eriksen") ?? data[0]);
      })
      .catch((err) => setError(String(err)));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (!selected) return;
    setLoading(true);
    api
      .similar(selected.playerId, method, 10)
      .then((data) => {
        setSimilar(data);
        setCompareTarget(data.results[0] ?? null);
      })
      .catch((err) => setError(String(err)))
      .finally(() => setLoading(false));
  }, [selected, method]);

  useEffect(() => {
    if (!selected || !compareTarget) {
      setCompareData(null);
      return;
    }
    api.compare(selected.playerId, compareTarget.playerId).then(setCompareData).catch((err) => setError(String(err)));
  }, [selected, compareTarget]);

  if (error) {
    return (
      <div className="space-y-4">
        <h2 className="text-lg font-semibold">Player Explorer</h2>
        <ApiErrorBanner error={error} />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-lg font-semibold">Player Explorer</h2>
        <p className="max-w-3xl text-sm text-slate-500">
          Pick any of the 602 qualifying midfielders to see their most similar players under
          either similarity model, and a feature-by-feature breakdown of why.
        </p>
      </div>

      <section>
        <h2 className="mb-2 text-sm font-semibold uppercase tracking-wide text-slate-500">
          1. Pick a midfielder
        </h2>
        <PlayerSearch players={players} onSelect={setSelected} />
      </section>

      {selected && (
        <section className="rounded-lg border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex flex-wrap items-baseline justify-between gap-3">
            <div>
              <h3 className="text-xl font-semibold">{selected.name}</h3>
              <p className="text-sm text-slate-500">
                {selected.team} · {selected.minutesPlayed.toLocaleString()} minutes played
              </p>
            </div>
            <div className="flex gap-1 rounded-md bg-slate-100 p-1 text-sm">
              <button
                onClick={() => setMethod("baseline")}
                className={`rounded px-3 py-1 font-medium transition ${
                  method === "baseline" ? "bg-white shadow-sm" : "text-slate-500"
                }`}
              >
                Baseline (cosine)
              </button>
              <button
                onClick={() => setMethod("pca")}
                className={`rounded px-3 py-1 font-medium transition ${
                  method === "pca" ? "bg-white shadow-sm" : "text-slate-500"
                }`}
              >
                Alternative (PCA + Euclidean)
              </button>
            </div>
          </div>
        </section>
      )}

      <section>
        <h2 className="mb-2 text-sm font-semibold uppercase tracking-wide text-slate-500">
          2. Most similar players
        </h2>
        {loading && <p className="text-sm text-slate-400">Loading...</p>}
        {similar && (
          <div className="overflow-x-auto rounded-lg border border-slate-200 bg-white shadow-sm">
            <table className="w-full text-sm">
              <thead className="bg-slate-50 text-left text-xs uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-2">#</th>
                  <th className="px-4 py-2">Player</th>
                  <th className="px-4 py-2">Team</th>
                  <th className="px-4 py-2">Minutes</th>
                  <th className="px-4 py-2 text-right">
                    {similar.scoreType === "similarity" ? "Similarity" : "Distance"}
                  </th>
                </tr>
              </thead>
              <tbody>
                {similar.results.map((r) => (
                  <tr
                    key={r.playerId}
                    onClick={() => setCompareTarget(r)}
                    className={`cursor-pointer border-t border-slate-100 transition hover:bg-emerald-50 ${
                      compareTarget?.playerId === r.playerId ? "bg-emerald-50" : ""
                    }`}
                  >
                    <td className="px-4 py-2 text-slate-400">{r.rank}</td>
                    <td className="px-4 py-2 font-medium">{r.name}</td>
                    <td className="px-4 py-2 text-slate-500">{r.team}</td>
                    <td className="px-4 py-2 text-slate-500">{r.minutesPlayed.toLocaleString()}</td>
                    <td className="px-4 py-2 text-right font-mono">{r.score.toFixed(3)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {compareData && (
        <section className="rounded-lg border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="mb-2 text-sm font-semibold uppercase tracking-wide text-slate-500">
            3. Why are they similar?
          </h2>
          <CompareChart data={compareData} />
        </section>
      )}
    </div>
  );
}
