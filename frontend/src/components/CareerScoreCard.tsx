import type { CareerScore } from "@/lib/types";
import { Card, CardTitle } from "@/components/ui/card";

const DIM_LABELS: Record<string, string> = {
  ats_alignment: "ATS Alignment",
  experience_depth: "Experience Depth",
  skills_breadth: "Skills Breadth",
  education_premium: "Education Premium",
  market_readiness: "Market Readiness",
};

export function CareerScoreCard({ score }: { score: CareerScore }) {
  const radius = 70;
  const circumference = 2 * Math.PI * radius;
  const ratio = Math.min(1, Math.max(0, score.total / 1000));
  const offset = circumference * (1 - ratio);

  const maxDim = Math.max(...Object.values(score.breakdown), 1);

  return (
    <Card>
      <CardTitle>Career Score</CardTitle>
      <div className="mt-6 flex flex-col items-center gap-6 md:flex-row md:items-start md:gap-10">
        <div className="relative flex h-44 w-44 shrink-0 items-center justify-center">
          <svg
            viewBox="0 0 180 180"
            className="absolute inset-0 h-full w-full -rotate-90"
          >
            <circle
              cx="90"
              cy="90"
              r={radius}
              fill="none"
              stroke="#cdd4cc"
              strokeWidth="12"
            />
            <circle
              cx="90"
              cy="90"
              r={radius}
              fill="none"
              stroke="#1a6b38"
              strokeWidth="12"
              strokeLinecap="round"
              strokeDasharray={circumference}
              strokeDashoffset={offset}
            />
          </svg>
          <div className="text-center">
            <p className="text-4xl font-bold text-foreground">{score.total}</p>
            <p className="text-xs text-muted">of 1000</p>
          </div>
        </div>
        <div className="flex-1 space-y-3">
          <div className="flex items-center gap-3">
            <span className="rounded-xl bg-primaryBg px-3 py-1 text-sm font-semibold text-primary">
              Grade {score.grade}
            </span>
            <span className="text-sm text-muted">{score.label}</span>
          </div>
          <p className="text-sm text-muted">
            ~{score.percentile}% percentile vs. a calibrated tech population.
          </p>
          <ul className="mt-3 space-y-2">
            {Object.entries(score.breakdown).map(([key, value]) => (
              <li key={key}>
                <div className="flex items-center justify-between text-xs text-muted">
                  <span>{DIM_LABELS[key] ?? key}</span>
                  <span>{value} pts</span>
                </div>
                <div className="mt-1 h-2 rounded-full bg-bg">
                  <div
                    className="h-2 rounded-full bg-primary"
                    style={{
                      width: `${Math.min(100, (Number(value) / maxDim) * 100)}%`,
                    }}
                  />
                </div>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </Card>
  );
}
