"use client";

import { useState } from "react";
import type { AgentTraceStep, MarketInsights } from "@/lib/types";
import { ChevronDown, ChevronRight, Cpu, Database, Brain, CheckCircle2, AlertCircle } from "lucide-react";

interface AgentTracePanelProps {
  trace: AgentTraceStep[];
  marketInsights?: MarketInsights;
  backend?: string;
}

const AGENT_COLORS: Record<string, string> = {
  CoordinatorAgent: "bg-purple-100 text-purple-800 border-purple-200",
  ProfileAgent: "bg-blue-100 text-blue-800 border-blue-200",
  MarketAgent: "bg-emerald-100 text-emerald-800 border-emerald-200",
  CoachAgent: "bg-amber-100 text-amber-800 border-amber-200",
  CriticLoop: "bg-rose-100 text-rose-800 border-rose-200",
  CriticAgent: "bg-rose-100 text-rose-800 border-rose-200",
};

const ACTION_ICONS: Record<string, React.ReactNode> = {
  tool_call: <Database className="h-3.5 w-3.5" />,
  tool_response: <CheckCircle2 className="h-3.5 w-3.5 text-green-600" />,
  reasoning: <Brain className="h-3.5 w-3.5" />,
  pipeline_start: <Cpu className="h-3.5 w-3.5" />,
  pipeline_complete: <CheckCircle2 className="h-3.5 w-3.5" />,
};

function agentColor(agent: string): string {
  for (const key of Object.keys(AGENT_COLORS)) {
    if (agent.includes(key)) return AGENT_COLORS[key];
  }
  return "bg-gray-100 text-gray-700 border-gray-200";
}

function TraceStep({ step, index }: { step: AgentTraceStep; index: number }) {
  const [open, setOpen] = useState(false);
  const hasDetail =
    step.tool_input_summary || step.tool_output_summary || step.reasoning;

  return (
    <div className="flex gap-3">
      {/* Timeline spine */}
      <div className="flex flex-col items-center">
        <div className="flex h-7 w-7 items-center justify-center rounded-full border border-border bg-surface text-xs font-semibold text-muted">
          {index + 1}
        </div>
        <div className="w-px flex-1 bg-border" />
      </div>

      {/* Content */}
      <div className="mb-3 min-w-0 flex-1 rounded-xl border border-border bg-white px-4 py-3 shadow-sm">
        <div className="flex items-center justify-between gap-2">
          <div className="flex min-w-0 flex-wrap items-center gap-2">
            <span
              className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-xs font-medium ${agentColor(step.agent)}`}
            >
              {step.agent}
            </span>
            <span className="inline-flex items-center gap-1 text-xs text-muted">
              {ACTION_ICONS[step.action] ?? <AlertCircle className="h-3.5 w-3.5" />}
              {step.action.replace(/_/g, " ")}
            </span>
            {step.tool_called && (
              <code className="rounded bg-gray-100 px-1.5 py-0.5 text-xs text-gray-700">
                {step.tool_called}
              </code>
            )}
          </div>
          {hasDetail && (
            <button
              onClick={() => setOpen((o) => !o)}
              className="ml-2 shrink-0 text-muted hover:text-foreground"
            >
              {open ? (
                <ChevronDown className="h-4 w-4" />
              ) : (
                <ChevronRight className="h-4 w-4" />
              )}
            </button>
          )}
        </div>

        {open && hasDetail && (
          <div className="mt-3 space-y-2 border-t border-border pt-3">
            {step.reasoning && (
              <div>
                <p className="mb-1 text-xs font-semibold uppercase tracking-wide text-muted">
                  Reasoning
                </p>
                <p className="text-sm text-foreground">{step.reasoning}</p>
              </div>
            )}
            {step.tool_input_summary && (
              <div>
                <p className="mb-1 text-xs font-semibold uppercase tracking-wide text-muted">
                  Input
                </p>
                <pre className="overflow-x-auto rounded bg-gray-50 p-2 text-xs text-gray-700">
                  {step.tool_input_summary}
                </pre>
              </div>
            )}
            {step.tool_output_summary && (
              <div>
                <p className="mb-1 text-xs font-semibold uppercase tracking-wide text-muted">
                  Output
                </p>
                <pre className="overflow-x-auto rounded bg-gray-50 p-2 text-xs text-gray-700">
                  {step.tool_output_summary}
                </pre>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

function MarketInsightsPanel({ insights }: { insights: MarketInsights }) {
  const jobs = insights.top_matching_jobs ?? [];
  const titles = insights.most_demanded_titles ?? [];

  if (jobs.length === 0 && titles.length === 0) return null;

  return (
    <div className="mt-4 rounded-xl border border-emerald-200 bg-emerald-50 p-4">
      <h4 className="mb-3 text-sm font-semibold text-emerald-900">
        Live Market Data from MongoDB Atlas
      </h4>
      {titles.length > 0 && (
        <div className="mb-3">
          <p className="mb-1.5 text-xs font-medium text-emerald-800">
            Most demanded roles matching your profile
          </p>
          <div className="flex flex-wrap gap-2">
            {titles.map((t) => (
              <span
                key={t}
                className="rounded-full bg-emerald-100 px-2.5 py-1 text-xs font-medium text-emerald-800"
              >
                {t}
              </span>
            ))}
          </div>
        </div>
      )}
      {jobs.length > 0 && (
        <div>
          <p className="mb-1.5 text-xs font-medium text-emerald-800">
            {jobs.length} matching job{jobs.length !== 1 ? "s" : ""} found via dynamic MongoDB query
          </p>
          {insights.query_used && (
            <pre className="mt-1 overflow-x-auto rounded bg-emerald-100 p-2 text-xs text-emerald-900">
              {JSON.stringify(insights.query_used, null, 2)}
            </pre>
          )}
        </div>
      )}
      {insights.prior_session_found && (
        <p className="mt-2 text-xs text-emerald-700">
          Prior session found — agent compared your progress over time.
        </p>
      )}
    </div>
  );
}

export function AgentTracePanel({
  trace,
  marketInsights,
  backend,
}: AgentTracePanelProps) {
  const [open, setOpen] = useState(false);

  const isAgentic =
    backend && backend !== "deterministic_fallback" &&
    backend !== "unknown";

  const toolCallCount = trace.filter((s) => s.action === "tool_call").length;
  const agentCount = new Set(trace.map((s) => s.agent)).size;

  return (
    <div className="overflow-hidden rounded-2xl border border-border bg-surface shadow-sm">
      {/* Header — always visible */}
      <button
        onClick={() => setOpen((o) => !o)}
        className="flex w-full items-center justify-between px-5 py-4 text-left"
      >
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-primary/10">
            <Cpu className="h-5 w-5 text-primary" />
          </div>
          <div>
            <p className="font-semibold text-foreground">Agent Reasoning Trace</p>
            <p className="text-sm text-muted">
              {isAgentic
                ? `${agentCount} agents · ${toolCallCount} tool calls · powered by ${backend}`
                : `${toolCallCount} tool calls · deterministic fallback`}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          {isAgentic ? (
            <span className="rounded-full bg-primary/10 px-2.5 py-1 text-xs font-semibold text-primary">
              Agentic
            </span>
          ) : (
            <span className="rounded-full bg-gray-100 px-2.5 py-1 text-xs font-semibold text-gray-600">
              Fallback
            </span>
          )}
          {open ? (
            <ChevronDown className="h-5 w-5 text-muted" />
          ) : (
            <ChevronRight className="h-5 w-5 text-muted" />
          )}
        </div>
      </button>

      {open && (
        <div className="border-t border-border px-5 pb-5 pt-4">
          {/* Agent legend */}
          <div className="mb-4 flex flex-wrap gap-2">
            {Object.entries(AGENT_COLORS).map(([name, cls]) => (
              <span
                key={name}
                className={`inline-flex items-center rounded-full border px-2 py-0.5 text-xs font-medium ${cls}`}
              >
                {name}
              </span>
            ))}
          </div>

          {/* Market insights */}
          {marketInsights && (
            <MarketInsightsPanel insights={marketInsights} />
          )}

          {/* Trace steps */}
          <div className="mt-4">
            {trace.length === 0 ? (
              <p className="text-sm text-muted">No trace recorded.</p>
            ) : (
              trace.map((step, i) => (
                <TraceStep key={i} step={step} index={i} />
              ))
            )}
          </div>
        </div>
      )}
    </div>
  );
}
