"use client";

import type { StabilityGroup } from "@/lib/api";

// Recharts has no box-and-whisker chart, so this draws one directly as SVG
// from the five-number summary the API already computed from the real
// stability_results.csv -- nothing here is re-derived or approximated.
export default function BoxPlot({
  groups,
  order,
}: {
  groups: { group: StabilityGroup; label: string }[];
  order: string[];
}) {
  const width = 900;
  const height = 420;
  const margin = { top: 20, right: 20, bottom: 90, left: 50 };
  const plotWidth = width - margin.left - margin.right;
  const plotHeight = height - margin.top - margin.bottom;

  const n = groups.length;
  const slot = plotWidth / n;
  const boxWidth = Math.min(50, slot * 0.5);

  const y = (v: number) => margin.top + plotHeight * (1 - v);

  return (
    <svg width="100%" viewBox={`0 0 ${width} ${height}`} role="img" aria-label="Stability boxplot">
      {/* gridlines */}
      {[0, 0.2, 0.4, 0.6, 0.8, 1.0].map((v) => (
        <g key={v}>
          <line
            x1={margin.left}
            x2={width - margin.right}
            y1={y(v)}
            y2={y(v)}
            stroke="#e2e8f0"
          />
          <text x={margin.left - 8} y={y(v) + 4} textAnchor="end" fontSize={11} fill="#64748b">
            {v.toFixed(1)}
          </text>
        </g>
      ))}
      <text
        x={14}
        y={margin.top + plotHeight / 2}
        fontSize={12}
        fill="#475569"
        transform={`rotate(-90 14 ${margin.top + plotHeight / 2})`}
        textAnchor="middle"
      >
        Jaccard overlap with baseline
      </text>

      {groups.map(({ group, label }, i) => {
        const cx = margin.left + slot * i + slot / 2;
        return (
          <g key={`${group.experiment}-${group.variant}`}>
            {/* whiskers */}
            <line x1={cx} x2={cx} y1={y(group.min)} y2={y(group.max)} stroke="#64748b" />
            <line x1={cx - boxWidth / 4} x2={cx + boxWidth / 4} y1={y(group.min)} y2={y(group.min)} stroke="#64748b" />
            <line x1={cx - boxWidth / 4} x2={cx + boxWidth / 4} y1={y(group.max)} y2={y(group.max)} stroke="#64748b" />
            {/* box (q1-q3) */}
            <rect
              x={cx - boxWidth / 2}
              y={y(group.q3)}
              width={boxWidth}
              height={Math.max(1, y(group.q1) - y(group.q3))}
              fill="#a7f3d0"
              stroke="#059669"
            />
            {/* median */}
            <line
              x1={cx - boxWidth / 2}
              x2={cx + boxWidth / 2}
              y1={y(group.median)}
              y2={y(group.median)}
              stroke="#047857"
              strokeWidth={2}
            />
            {/* label */}
            <text
              x={cx}
              y={height - margin.bottom + 16}
              fontSize={11}
              fill="#475569"
              textAnchor="end"
              transform={`rotate(-35 ${cx} ${height - margin.bottom + 16})`}
            >
              {label}
            </text>
          </g>
        );
      })}
    </svg>
  );
}
