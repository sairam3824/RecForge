type MetricCardProps = {
  label: string;
  value: string | number;
  hint?: string;
};

export function MetricCard({ label, value, hint }: MetricCardProps) {
  return (
    <article className="rounded-[2rem] border border-white/80 bg-white/90 p-5 shadow-card">
      <p className="text-sm uppercase tracking-[0.2em] text-ink/45">{label}</p>
      <p className="mt-3 font-display text-4xl font-semibold text-ink">{value}</p>
      {hint ? <p className="mt-2 text-sm text-ink/60">{hint}</p> : null}
    </article>
  );
}

