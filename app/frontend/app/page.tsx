import Link from "next/link";

const STATS = [
  { value: "602", label: "qualifying midfielders" },
  { value: "1,941", label: "matches across 7 competitions" },
  { value: "16", label: "per-90 on-ball features" },
  { value: "4", label: "ways the model was stress-tested" },
];

const TOOLS = [
  {
    href: "/explorer",
    title: "Player Explorer",
    description:
      "Pick any qualifying midfielder, compare the baseline and alternative similarity models, and see a feature-by-feature breakdown of why two players are considered similar.",
  },
  {
    href: "/similarity-map",
    title: "Similarity Map",
    description:
      "Every qualifying midfielder plotted in 2D by playing style. Click any point to jump straight to that player in the Explorer.",
  },
  {
    href: "/stability",
    title: "Stability Lab",
    description:
      "The project's core finding as an interactive boxplot, plus a live slider over the minutes threshold that reruns the real model in real time.",
  },
];

export default function HomePage() {
  return (
    <div className="space-y-12">
      <section className="space-y-5">
        <p className="text-sm font-medium text-emerald-700">A reproducibility study, not a scouting tool</p>
        <h1 className="text-3xl font-bold tracking-tight text-slate-900 sm:text-4xl">
          How stable are &ldquo;similar player&rdquo; recommendations, really?
        </h1>
        <p className="max-w-3xl text-base leading-relaxed text-slate-600">
          Recruitment tools routinely recommend &ldquo;similar players&rdquo; to scouts, but rarely
          report how sensitive those recommendations are to ordinary modelling choices. This
          project builds a real similarity model on public match-event data, then measures —
          formally, not anecdotally — how much its top-10 recommendations change when you resample
          the underlying matches, move the minutes threshold, drop a feature group, or switch
          similarity method. The headline finding: they change substantially, every time.
        </p>
        <div className="flex flex-wrap gap-3 pt-1">
          <Link
            href="/explorer"
            className="rounded-md bg-emerald-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-emerald-700"
          >
            Open the Explorer
          </Link>
          <a
            href="https://github.com/ellisegrant/player-similarities/blob/main/reports/paper.md"
            target="_blank"
            rel="noreferrer"
            className="rounded-md border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 transition hover:bg-slate-100"
          >
            Read the full paper ↗
          </a>
        </div>
      </section>

      <section className="grid grid-cols-2 gap-4 sm:grid-cols-4">
        {STATS.map((stat) => (
          <div key={stat.label} className="rounded-lg border border-slate-200 bg-white p-4 text-center shadow-sm">
            <p className="text-2xl font-bold text-slate-900">{stat.value}</p>
            <p className="mt-1 text-xs text-slate-500">{stat.label}</p>
          </div>
        ))}
      </section>

      <section className="space-y-4">
        <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">Explore the tools</h2>
        <div className="grid grid-cols-1 gap-5 md:grid-cols-3">
          {TOOLS.map((tool) => (
            <Link
              key={tool.href}
              href={tool.href}
              className="group flex flex-col rounded-lg border border-slate-200 bg-white p-5 shadow-sm transition hover:border-emerald-300 hover:shadow-md"
            >
              <h3 className="font-semibold text-slate-900 group-hover:text-emerald-700">{tool.title}</h3>
              <p className="mt-2 flex-1 text-sm leading-relaxed text-slate-500">{tool.description}</p>
              <span className="mt-4 text-sm font-medium text-emerald-700">Open →</span>
            </Link>
          ))}
        </div>
      </section>

      <section className="rounded-lg border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="mb-2 text-sm font-semibold uppercase tracking-wide text-slate-500">
          The one-sentence result
        </h2>
        <p className="text-sm leading-relaxed text-slate-600">
          Across every perturbation tested — resampling 20% of a season&apos;s matches, shifting
          the minutes cutoff, dropping a feature group, or switching similarity method entirely —
          the measured overlap with the baseline top-10 (Jaccard) ranged from about{" "}
          <strong>0.29 to 0.80</strong>, meaning no single modelling choice produced a
          recommendation list that stayed more than ~80% intact, and some changed the majority of
          the list. See the <strong>Stability Lab</strong> for the full breakdown, or the{" "}
          <a
            href="https://github.com/ellisegrant/player-similarities/blob/main/reports/paper.md"
            target="_blank"
            rel="noreferrer"
            className="text-emerald-700 underline"
          >
            paper
          </a>{" "}
          for the complete methodology, limitations, and data-quality notes.
        </p>
      </section>
    </div>
  );
}
