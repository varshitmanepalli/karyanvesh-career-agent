"use client";

import { MicOff, Sparkles } from "lucide-react";
import { Card, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import type { CompleteInterviewResponse } from "@/lib/types";

interface Props {
  data: CompleteInterviewResponse;
  onRestart?: () => void;
  onTryAnother?: () => void;
}

export function InterviewResultsCard({
  data,
  onRestart,
  onTryAnother,
}: Props) {
  const radius = 64;
  const circumference = 2 * Math.PI * radius;
  const ratio = Math.min(1, Math.max(0, data.overall_score / 100));
  const offset = circumference * (1 - ratio);
  const grade = scoreToGrade(data.overall_score);

  return (
    <Card>
      <CardTitle>Your interview results</CardTitle>
      <div className="mt-4 flex flex-col gap-6">
        <div className="flex flex-col items-center gap-6 md:flex-row md:items-start md:gap-10">
          <div className="relative flex h-40 w-40 shrink-0 items-center justify-center">
            <svg
              viewBox="0 0 160 160"
              className="absolute inset-0 h-full w-full -rotate-90"
            >
              <circle
                cx="80"
                cy="80"
                r={radius}
                fill="none"
                stroke="#cdd4cc"
                strokeWidth="12"
              />
              <circle
                cx="80"
                cy="80"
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
              <p className="text-4xl font-bold text-foreground">
                {data.overall_score}
              </p>
              <p className="text-xs text-muted">of 100</p>
            </div>
          </div>
          <div className="flex-1 space-y-3">
            <span className="inline-flex rounded-xl bg-primaryBg px-3 py-1 text-sm font-semibold text-primary">
              Grade {grade}
            </span>
            <p className="text-sm text-foreground">{data.overall_feedback}</p>
          </div>
        </div>

        <ol className="space-y-3">
          {data.evaluations.map((e, i) => (
            <li
              key={e.question_id}
              className="rounded-xl border border-border bg-bg/40 p-4"
            >
              <div className="flex items-start justify-between gap-3">
                <p className="text-sm font-medium text-foreground">
                  Q{i + 1}. {e.question}
                </p>
                <span className="shrink-0 rounded-xl bg-primaryBg px-3 py-1 text-sm font-semibold text-primary">
                  {e.score}/10
                </span>
              </div>
              <p className="mt-2 text-sm text-muted">{e.feedback}</p>
              {e.missed_keywords.length ? (
                <div className="mt-2 flex flex-wrap gap-2">
                  {e.missed_keywords.slice(0, 5).map((k) => (
                    <span
                      key={k}
                      className="rounded-full border border-border px-2.5 py-0.5 text-xs font-medium text-muted"
                    >
                      Missed: {k}
                    </span>
                  ))}
                </div>
              ) : null}
            </li>
          ))}
        </ol>

        <div className="flex flex-wrap gap-3">
          {onRestart ? (
            <Button onClick={onRestart}>
              <Sparkles className="h-4 w-4" /> Try Again
            </Button>
          ) : null}
          {onTryAnother ? (
            <Button variant="outline" onClick={onTryAnother}>
              <MicOff className="h-4 w-4" /> Practice Another Role
            </Button>
          ) : null}
        </div>
      </div>
    </Card>
  );
}

function scoreToGrade(score: number): string {
  if (score >= 90) return "A+";
  if (score >= 80) return "A";
  if (score >= 70) return "B";
  if (score >= 60) return "C";
  if (score >= 40) return "D";
  return "F";
}
