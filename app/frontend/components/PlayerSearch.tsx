"use client";

import { useMemo, useState } from "react";
import type { Player } from "@/lib/api";

export default function PlayerSearch({
  players,
  onSelect,
  placeholder = "Search a midfielder by name...",
}: {
  players: Player[];
  onSelect: (player: Player) => void;
  placeholder?: string;
}) {
  const [query, setQuery] = useState("");
  const [open, setOpen] = useState(false);

  const matches = useMemo(() => {
    if (!query.trim()) return [];
    const q = query.toLowerCase();
    return players
      .filter((p) => p.name.toLowerCase().includes(q) || p.team.toLowerCase().includes(q))
      .slice(0, 8);
  }, [players, query]);

  return (
    <div className="relative">
      <input
        className="w-full rounded-md border border-slate-300 px-3 py-2 text-sm shadow-sm focus:border-emerald-500 focus:outline-none focus:ring-1 focus:ring-emerald-500"
        placeholder={placeholder}
        value={query}
        onChange={(e) => {
          setQuery(e.target.value);
          setOpen(true);
        }}
        onFocus={() => setOpen(true)}
        onBlur={() => setTimeout(() => setOpen(false), 150)}
      />
      {open && matches.length > 0 && (
        <ul className="absolute z-10 mt-1 w-full rounded-md border border-slate-200 bg-white shadow-lg">
          {matches.map((p) => (
            <li key={p.playerId}>
              <button
                className="flex w-full items-center justify-between px-3 py-2 text-left text-sm hover:bg-emerald-50"
                onMouseDown={() => {
                  onSelect(p);
                  setQuery("");
                  setOpen(false);
                }}
              >
                <span className="font-medium">{p.name}</span>
                <span className="text-slate-400">{p.team}</span>
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
