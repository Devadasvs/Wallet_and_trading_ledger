import type { Tone } from "../utils/format";

interface StatCardProps {
  label: string;
  value: string;
  tone?: Tone;
  hint?: string;
}

export function StatCard({ label, value, tone = "neutral", hint }: StatCardProps) {
  return (
    <div className={`card stat stat-${tone}`}>
      <span className="stat-label">{label}</span>
      <span className="stat-value">{value}</span>
      {hint && <span className="stat-hint">{hint}</span>}
    </div>
  );
}
