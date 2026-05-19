"use client";

import { useEffect, useState, type ReactNode } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { Loader2, Mic, Cpu } from "lucide-react";
import { ATSResultCard } from "@/components/ATSResultCard";
import { CareerScoreCard } from "@/components/CareerScoreCard";
import { DisplacementRiskCard } from "@/components/DisplacementRiskCard";
import { ReskillingPlanCard } from "@/components/ReskillingPlanCard";
import { CareerReportView } from "@/components/CareerReport";
import { MockInterviewCard } from "@/components/MockInterviewCard";
import { AgentTracePanel } from "@/components/AgentTracePanel";
import { getAnalysis, getReport } from "@/lib/api";
import type { CareerAnalysis, CareerReport } from "@/lib/types";

type TabKey =
  | "overview"
  | "ats"
  | "score"
  | "risk"
  | "plan"
  | "report"
  | "interview"
  | "agent";

const TABS: { key: TabKey; label: string; icon?: ReactNode }[] = [
  { key: "overview", label: "Overview" },
  { key: "ats", label: "ATS Match" },
  { key: "score", label: "Career Score" },
  { key: "risk", label: "Displacement Risk" },
  { key: "plan", label: "Reskilling Plan" },
  { key: "report", label: "Full Report" },
  { key: "interview", label: "Mock Interview", icon: <Mic className="h-4 w-4" /> },
  { key: "agent", label: "Agent Trace", icon: <Cpu className="h-4 w-4" /> },
];

export default function ResultsPage() {
  const params = useParams<{ sessionId: string }>();
  const sessionId = params?.sessionId as string;
  const [analysis, setAnalysis] = useState<CareerAnalysis | null>(null);
  const [report, setReport] = useState<CareerReport | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [tab, setTab] = useState<TabKey>("overview");

  useEffect(() => {
    if (!sessionId) return;
    let cancelled = false;

    const fetchAll = async () => {
      try {
        const analysisRes = (await getAnalysis(sessionId)) as
          | CareerAnalysis
          | { status: string };
        if ("ats_result" in analysisRes && !cancelled) {
          setAnalysis(analysisRes);
        }
        const reportRes = (await getReport(sessionId)) as
          | CareerReport
          | { status: string };
        if ("markdown" in reportRes && !cancelled) {
          setReport(reportRes);
        }
      } catch (err) {
        if (!cancelled) {
          setError(
            err instanceof Error
              ? err.message
              : "Could not load your report."
          );
        }
      }
    };

    fetchAll();
    const interval = setInterval(() => {
      if (!analysis || !report) fetchAll();
    }, 2500);
    return () => {
      cancelled = true;
      clearInterval(interval);
    };
  }, [sessionId, analysis, report]);

  if (error) {
    return (
      <main className="mx-auto flex min-h-screen max-w-3xl flex-col items-start gap-6 px-6 py-16">
        <Link href="/" className="text-sm text-muted hover:text-primary">
          ← Home
        </Link>
        <div className="rounded-2xl border border-red-200 bg-red-50 p-6 text-sm text-red-800">
          {error}
        </div>
      </main>
    );
  }

  if (!analysis || !report) {
    return (
      <main className="flex min-h-screen items-center justify-center px-6 py-16">
        <div className="flex flex-col items-center gap-3 text-muted">
          <Loader2 className="h-6 w-6 animate-spin text-primary" />
          <p>Finishing your Career Intelligence Report…</p>
        </div>
      </main>
    );
  }

  return (
    <main className="mx-auto flex max-w-6xl flex-col gap-8 px-6 py-12">
      <header className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <Link
            href="/"
            className="text-sm text-muted hover:text-primary"
          >
            ← Home
          </Link>
          <h1 className="mt-2 text-3xl font-semibold">
            {report.parsed_resume.name || "Your"} Career Intelligence Report
          </h1>
          <p className="text-sm text-muted">
            {report.parsed_resume.current_title || "Professional"} ·{" "}
            {report.parsed_resume.years_of_experience} yrs exp.
          </p>
        </div>
      </header>

      <nav className="flex flex-wrap gap-2 rounded-2xl border border-border bg-surface p-1.5">
        {TABS.map((t) => (
          <button
            key={t.key}
            onClick={() => setTab(t.key)}
            className={`inline-flex items-center gap-1.5 rounded-xl px-3 py-2 text-sm font-medium transition-colors ${
              tab === t.key
                ? "bg-primary text-white"
                : "text-foreground hover:bg-primaryBg"
            }`}
          >
            {t.icon}
            {t.label}
          </button>
        ))}
      </nav>

      <div className="grid gap-6">
        {tab === "overview" ? (
          <div className="grid gap-6 md:grid-cols-2">
            <CareerScoreCard score={analysis.career_score} />
            <DisplacementRiskCard risk={analysis.displacement_risk} />
            <div className="md:col-span-2">
              <ATSResultCard
                ats={analysis.ats_result}
                analysisSessionId={sessionId}
              />
            </div>
          </div>
        ) : null}
        {tab === "ats" ? (
          <ATSResultCard
            ats={analysis.ats_result}
            analysisSessionId={sessionId}
          />
        ) : null}
        {tab === "score" ? (
          <CareerScoreCard score={analysis.career_score} />
        ) : null}
        {tab === "risk" ? (
          <DisplacementRiskCard risk={analysis.displacement_risk} />
        ) : null}
        {tab === "plan" ? (
          <ReskillingPlanCard plan={analysis.reskilling_plan} />
        ) : null}
        {tab === "report" ? (
          <CareerReportView
            markdown={report.markdown}
            sessionId={report.session_id}
          />
        ) : null}
        {tab === "interview" ? (
          <MockInterviewCard analysisSessionId={sessionId} jobIndex={0} />
        ) : null}
        {tab === "agent" ? (
          <AgentTracePanel
            trace={analysis.agent_trace ?? []}
            marketInsights={analysis.market_insights}
            backend={analysis.agent_backend}
          />
        ) : null}
      </div>
    </main>
  );
}
