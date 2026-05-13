import type { ReskillingPlan } from "@/lib/types";
import { Card, CardTitle } from "@/components/ui/card";

const PRIORITY_BADGE: Record<string, string> = {
  critical: "bg-red-100 text-red-800",
  high: "bg-orange-100 text-orange-800",
  medium: "bg-yellow-100 text-yellow-800",
  low: "bg-primaryBg text-primary",
};

export function ReskillingPlanCard({ plan }: { plan: ReskillingPlan }) {
  return (
    <Card>
      <CardTitle>Reskilling Plan</CardTitle>
      <div className="mt-3 flex flex-wrap items-center gap-3 text-sm">
        <span className="rounded-xl bg-primaryBg px-3 py-1 font-semibold text-primary">
          +{plan.estimated_score_improvement} pts potential
        </span>
        <span className="text-muted">
          Closing your top {plan.top_skills_to_learn.length} gaps could move you up an entire tier.
        </span>
      </div>

      {plan.top_skills_to_learn.length ? (
        <div className="mt-5">
          <p className="text-xs font-medium uppercase tracking-wide text-muted">
            Skills to prioritise
          </p>
          <div className="mt-2 flex flex-wrap gap-2">
            {plan.top_skills_to_learn.map((s) => (
              <span
                key={s}
                className="rounded-full bg-primaryBg px-3 py-1 text-sm font-medium text-primary"
              >
                {s}
              </span>
            ))}
          </div>
        </div>
      ) : null}

      <div className="mt-6 grid gap-3 md:grid-cols-2">
        {plan.learning_paths.map((lp) => (
          <div
            key={`${lp.skill}-${lp.course_name}`}
            className="rounded-xl border border-border bg-bg/40 p-4"
          >
            <div className="flex items-start justify-between gap-3">
              <p className="text-base font-semibold text-foreground">{lp.skill}</p>
              <span
                className={`rounded-full px-2 py-0.5 text-xs font-medium ${
                  PRIORITY_BADGE[lp.priority] ?? "bg-primaryBg text-primary"
                }`}
              >
                {lp.priority}
              </span>
            </div>
            <p className="mt-1 text-sm font-medium text-foreground">
              {lp.course_name}
            </p>
            <p className="text-xs text-muted">
              {lp.platform} · {lp.duration_weeks} weeks
            </p>
            {lp.why ? (
              <p className="mt-2 text-xs text-muted">{lp.why}</p>
            ) : null}
          </div>
        ))}
      </div>

      <div className="mt-6">
        <p className="text-xs font-medium uppercase tracking-wide text-muted">
          90-Day Plan
        </p>
        <ol className="mt-2 space-y-1 text-sm">
          {plan.ninety_day_plan.map((step) => (
            <li key={step} className="flex gap-2">
              <span className="text-primary">→</span>
              <span>{step}</span>
            </li>
          ))}
        </ol>
      </div>
    </Card>
  );
}
