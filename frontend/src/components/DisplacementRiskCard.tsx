import type { DisplacementRisk } from "@/lib/types";
import { Card, CardTitle } from "@/components/ui/card";

const RISK_COLORS: Record<string, string> = {
  Low: "bg-green-100 text-green-800",
  Medium: "bg-yellow-100 text-yellow-800",
  High: "bg-orange-100 text-orange-800",
  Critical: "bg-red-100 text-red-800",
};

export function DisplacementRiskCard({ risk }: { risk: DisplacementRisk }) {
  const ratio = Math.min(100, Math.max(0, risk.score));
  return (
    <Card>
      <CardTitle>AI Displacement Risk</CardTitle>
      <div className="mt-4 flex flex-wrap items-center gap-4">
        <span
          className={`rounded-xl px-3 py-1 text-sm font-semibold ${
            RISK_COLORS[risk.risk_level] ?? "bg-primaryBg text-primary"
          }`}
        >
          {risk.risk_level}
        </span>
        <span className="text-sm text-muted">
          ~{risk.timeline_years}-year horizon
        </span>
      </div>
      <div className="mt-5">
        <div className="flex items-end justify-between">
          <p className="text-3xl font-bold text-foreground">{risk.score}</p>
          <p className="text-xs text-muted">of 100</p>
        </div>
        <div className="mt-2 h-3 rounded-full bg-bg">
          <div
            className={`h-3 rounded-full ${
              risk.risk_level === "Critical"
                ? "bg-red-500"
                : risk.risk_level === "High"
                ? "bg-orange-500"
                : risk.risk_level === "Medium"
                ? "bg-yellow-500"
                : "bg-primary"
            }`}
            style={{ width: `${ratio}%` }}
          />
        </div>
      </div>
      <div className="mt-6 grid gap-4 md:grid-cols-2">
        <div>
          <p className="text-xs font-medium uppercase tracking-wide text-muted">
            Automation threats
          </p>
          <ul className="mt-2 space-y-1 text-sm">
            {risk.top_automation_threats.map((t) => (
              <li key={t} className="flex gap-2">
                <span className="text-muted">•</span>
                <span>{t}</span>
              </li>
            ))}
          </ul>
        </div>
        <div>
          <p className="text-xs font-medium uppercase tracking-wide text-muted">
            Protective skills
          </p>
          <ul className="mt-2 space-y-1 text-sm">
            {risk.protective_skills.map((p) => (
              <li key={p} className="flex gap-2">
                <span className="text-primary">✓</span>
                <span>{p}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </Card>
  );
}
