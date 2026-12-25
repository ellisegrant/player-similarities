"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ReferenceLine,
  Tooltip,
  XAxis,
  YAxis,
  ResponsiveContainer,
} from "recharts";
import type { CompareResponse } from "@/lib/api";

export default function CompareChart({ data }: { data: CompareResponse }) {
  // Sort by how much the two players agree (closest z-scores first is less
  // interesting) -- show the biggest *shared* standout traits at the top by
  // sorting on the average of the two z-scores, descending.
  const rows = [...data.comparisons].sort(
    (a, b) => (b.zA + b.zB) / 2 - (a.zA + a.zB) / 2
  );

  return (
    <div>
      <p className="mb-3 text-sm text-slate-500">
        Standardised (z-score) values for {data.playerA.name} and {data.playerB.name}. Bars
        pointing the same way on a feature are part of why the model considers them similar;
        bars pointing opposite ways are where they differ.
      </p>
      <ResponsiveContainer width="100%" height={420}>
        <BarChart data={rows} layout="vertical" margin={{ left: 100, right: 20 }}>
          <CartesianGrid strokeDasharray="3 3" horizontal={false} />
          <XAxis type="number" domain={["auto", "auto"]} />
          <YAxis type="category" dataKey="label" width={140} tick={{ fontSize: 12 }} />
          <ReferenceLine x={0} stroke="#94a3b8" />
          <Tooltip
            formatter={(value, key) => [
              typeof value === "number" ? value.toFixed(2) : String(value),
              key === "zA" ? data.playerA.name : data.playerB.name,
            ]}
          />
          <Legend
            formatter={(key) => (key === "zA" ? data.playerA.name : data.playerB.name)}
          />
          <Bar dataKey="zA" fill="#059669" name="zA" radius={2} />
          <Bar dataKey="zB" fill="#2563eb" name="zB" radius={2} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
