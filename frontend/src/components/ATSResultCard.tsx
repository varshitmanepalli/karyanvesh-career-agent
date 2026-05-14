import Link from "next/link";
import { Mic } from "lucide-react";
import type { ATSResult } from "@/lib/types";
import { Card, CardTitle } from "@/components/ui/card";

export function ATSResultCard({
  ats,
  analysisSessionId,
}: {
  ats: ATSResult;
  analysisSessionId?: string;
}) {
  return (
    <Card>
      <CardTitle>ATS Match — Top 5 Jobs</CardTitle>
      <p className="mt-1 text-sm text-muted">
        Overall ATS score: <span className="font-semibold text-foreground">{ats.overall_ats_score}%</span>
      </p>
      <ol className="mt-6 space-y-5">
        {ats.top_matches.map((match, idx) => (
          <li
            key={`${match.job_title}-${match.company}`}
            className="rounded-xl border border-border bg-bg/40 p-4"
          >
            <div className="flex items-start justify-between gap-3">
              <div>
                <p className="text-base font-semibold text-foreground">
                  {match.job_title}
                </p>
                <p className="text-sm text-muted">{match.company}</p>
              </div>
              <span className="rounded-xl bg-primaryBg px-3 py-1 text-sm font-semibold text-primary">
                {match.match_score}%
              </span>
            </div>
            <div className="mt-3 h-2 rounded-full bg-bg">
              <div
                className="h-2 rounded-full bg-primary"
                style={{ width: `${Math.min(100, match.match_score)}%` }}
              />
            </div>
            {match.matched_skills.length ? (
              <div className="mt-3 flex flex-wrap gap-2">
                {match.matched_skills.slice(0, 8).map((s) => (
                  <span
                    key={`m-${s}`}
                    className="rounded-full bg-primaryBg px-2.5 py-0.5 text-xs font-medium text-primary"
                  >
                    {s}
                  </span>
                ))}
              </div>
            ) : null}
            {match.missing_skills.length ? (
              <div className="mt-2 flex flex-wrap gap-2">
                {match.missing_skills.slice(0, 6).map((s) => (
                  <span
                    key={`mi-${s}`}
                    className="rounded-full border border-border px-2.5 py-0.5 text-xs font-medium text-muted"
                  >
                    Missing: {s}
                  </span>
                ))}
              </div>
            ) : null}
            {match.recommendation ? (
              <p className="mt-3 text-sm text-foreground">
                <span className="font-medium">Recommendation:</span>{" "}
                {match.recommendation}
              </p>
            ) : null}
            {idx === 0 && analysisSessionId ? (
              <Link
                href={`/interview/${analysisSessionId}?job=0`}
                className="mt-4 inline-flex items-center gap-2 rounded-xl border border-primary px-3 py-1.5 text-sm font-medium text-primary hover:bg-primaryBg"
              >
                <Mic className="h-4 w-4" /> Practice Interview →
              </Link>
            ) : null}
          </li>
        ))}
      </ol>
    </Card>
  );
}
