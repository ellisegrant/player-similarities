"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import {
  CartesianGrid,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api, type PcaPoint } from "@/lib/api";
import ApiErrorBanner from "@/components/ApiErrorBanner";

export default function SimilarityMapPage() {
  const [points, setPoints] = useState<PcaPoint[]>([]);
  const [error, setError] = useState<string | null>(null);
  const router = useRouter();

  useEffect(() => {
    api.pca().then(setPoints).catch((err) => setError(String(err)));
  }, []);

  return (
    <div className="space-y-4">
      <div>
        <h2 className="text-lg font-semibold">Similarity map</h2>
        <p className="max-w-3xl text-sm text-slate-500">
          Every qualifying midfielder, projected down to 2 dimensions with PCA purely for
          visual layout (this 2D projection is for plotting only -- it is not the 10-component
          alternative method used to actually rank players in Step 5). Players whose on-ball
          style is similar tend to land near each other. Click any point to open that player in
          the Explorer.
        </p>
      </div>
      {error && <ApiErrorBanner error={error} />}
      {!error && <div className="rounded-lg border border-slate-200 bg-white p-4 shadow-sm">
        <ResponsiveContainer width="100%" height={560}>
          <ScatterChart margin={{ top: 20, right: 20, bottom: 20, left: 20 }}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis type="number" dataKey="x" name="PC1" tick={{ fontSize: 11 }} />
            <YAxis type="number" dataKey="y" name="PC2" tick={{ fontSize: 11 }} />
            <Tooltip
              cursor={{ strokeDasharray: "3 3" }}
              content={({ active, payload }) => {
                if (!active || !payload?.length) return null;
                const p = payload[0].payload as PcaPoint;
                return (
                  <div className="rounded-md border border-slate-200 bg-white px-3 py-2 text-xs shadow-lg">
                    <p className="font-semibold">{p.name}</p>
                    <p className="text-slate-500">{p.team}</p>
                  </div>
                );
              }}
            />
            <Scatter
              data={points}
              fill="#059669"
              fillOpacity={0.6}
              onClick={(point) => {
                const clicked = (point as { payload?: PcaPoint }).payload;
                if (clicked) router.push(`/explorer?player=${clicked.playerId}`);
              }}
              cursor="pointer"
            />
          </ScatterChart>
        </ResponsiveContainer>
      </div>}
    </div>
  );
}
