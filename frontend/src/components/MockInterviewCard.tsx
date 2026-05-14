"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Loader2, Mic, MicOff, Phone, PhoneOff, Sparkles } from "lucide-react";
import { Card, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import {
  completeInterview,
  createInterview,
  getInterview,
} from "@/lib/api";
import type {
  CompleteInterviewResponse,
  CreateInterviewResponse,
  InterviewMessage,
  InterviewQuestion,
} from "@/lib/types";

type UiState =
  | "IDLE"
  | "LOADING"
  | "READY"
  | "VOICE_ACTIVE"
  | "TEXT_ACTIVE"
  | "PROCESSING"
  | "RESULTS"
  | "ERROR";

interface Props {
  analysisSessionId: string;
  jobIndex?: number;
}

type VapiInstance = {
  start: (config: Record<string, unknown>) => Promise<unknown> | void;
  stop: () => void;
  on: (event: string, handler: (...args: unknown[]) => void) => void;
};

export function MockInterviewCard({
  analysisSessionId,
  jobIndex = 0,
}: Props) {
  const [uiState, setUiState] = useState<UiState>("IDLE");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [createResp, setCreateResp] = useState<CreateInterviewResponse | null>(
    null
  );
  const [messages, setMessages] = useState<InterviewMessage[]>([]);
  const [results, setResults] = useState<CompleteInterviewResponse | null>(
    null
  );
  const [textIdx, setTextIdx] = useState(0);
  const [draft, setDraft] = useState("");
  const vapiRef = useRef<VapiInstance | null>(null);

  const transcriptEndRef = useRef<HTMLDivElement | null>(null);
  useEffect(() => {
    transcriptEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const start = useCallback(async () => {
    setErrorMsg(null);
    setUiState("LOADING");
    try {
      const resp = await createInterview(analysisSessionId, jobIndex);
      setCreateResp(resp);
      setMessages([]);
      setResults(null);
      setTextIdx(0);
      setDraft("");
      setUiState("READY");
    } catch (err) {
      setErrorMsg(
        err instanceof Error ? err.message : "Could not start the interview."
      );
      setUiState("ERROR");
    }
  }, [analysisSessionId, jobIndex]);

  const startVoice = useCallback(async () => {
    if (!createResp || !createResp.vapi_api_key) return;
    try {
      const VapiModule = await import("@vapi-ai/web");
      const Vapi = (VapiModule.default || VapiModule) as unknown as new (
        key: string
      ) => VapiInstance;
      const vapi = new Vapi(createResp.vapi_api_key);
      vapiRef.current = vapi;

      vapi.on("call-start", () => setUiState("VOICE_ACTIVE"));
      vapi.on("message", (...args: unknown[]) => {
        const msg = args[0] as {
          type?: string;
          role?: string;
          transcript?: string;
          transcriptType?: string;
        };
        if (msg?.type === "transcript" && msg?.transcriptType === "final") {
          setMessages((prev) => [
            ...prev,
            {
              role: msg.role === "assistant" ? "assistant" : "user",
              content: msg.transcript || "",
              timestamp: new Date().toISOString(),
            },
          ]);
        }
      });
      vapi.on("call-end", () => {
        setUiState("PROCESSING");
        if (createResp.session_id) pollForResults(createResp.session_id);
      });
      vapi.on("error", (...args: unknown[]) => {
        const err = args[0] as { message?: string };
        setErrorMsg(err?.message || "Voice interview error");
        setUiState("ERROR");
      });

      setUiState("VOICE_ACTIVE");
      await vapi.start(createResp.vapi_config);
    } catch (err) {
      setErrorMsg(
        err instanceof Error
          ? err.message
          : "Failed to start the voice session."
      );
      setUiState("ERROR");
    }
  }, [createResp]);

  const endVoice = useCallback(() => {
    try {
      vapiRef.current?.stop();
    } catch {
      // ignore
    }
    setUiState("PROCESSING");
    if (createResp?.session_id) pollForResults(createResp.session_id);
  }, [createResp]);

  async function pollForResults(sessionId: string) {
    for (let i = 0; i < 30; i += 1) {
      try {
        const session = await getInterview(sessionId);
        if (session.status === "completed") {
          setResults({
            session_id: session.session_id,
            overall_score: session.overall_score ?? 0,
            overall_feedback: session.overall_feedback ?? "",
            evaluations: session.evaluations || [],
          });
          setUiState("RESULTS");
          return;
        }
        if (session.status === "error") {
          setErrorMsg("Server failed to finalize the interview.");
          setUiState("ERROR");
          return;
        }
      } catch {
        // keep polling
      }
      await new Promise((r) => setTimeout(r, 2000));
    }
    setErrorMsg("Timed out waiting for results.");
    setUiState("ERROR");
  }

  const startText = useCallback(() => {
    setUiState("TEXT_ACTIVE");
    setMessages([
      {
        role: "assistant",
        content: createResp?.questions?.[0]?.question ?? "",
        timestamp: new Date().toISOString(),
      },
    ]);
    setTextIdx(0);
    setDraft("");
  }, [createResp]);

  const submitTextAnswer = useCallback(async () => {
    if (!createResp) return;
    const questions = createResp.questions || [];
    const trimmed = draft.trim();
    if (trimmed.length < 30) return;

    const updatedMessages: InterviewMessage[] = [
      ...messages,
      {
        role: "user",
        content: trimmed,
        timestamp: new Date().toISOString(),
      },
    ];

    if (textIdx + 1 < questions.length) {
      const next = questions[textIdx + 1];
      updatedMessages.push({
        role: "assistant",
        content: next.question,
        timestamp: new Date().toISOString(),
      });
      setMessages(updatedMessages);
      setTextIdx(textIdx + 1);
      setDraft("");
      return;
    }

    setMessages(updatedMessages);
    setUiState("PROCESSING");
    try {
      const resp = await completeInterview(
        createResp.session_id,
        updatedMessages
      );
      setResults(resp);
      setUiState("RESULTS");
    } catch (err) {
      setErrorMsg(
        err instanceof Error ? err.message : "Failed to score the interview."
      );
      setUiState("ERROR");
    }
  }, [createResp, draft, messages, textIdx]);

  const restart = useCallback(() => {
    setCreateResp(null);
    setResults(null);
    setMessages([]);
    setUiState("IDLE");
  }, []);

  if (uiState === "IDLE") {
    return (
      <Card>
        <CardTitle>AI Mock Interviewer</CardTitle>
        <p className="mt-1 text-sm text-muted">
          Practice for your top ATS match. 5 targeted questions,
          per-answer feedback, scored 0–100. Works in voice or text mode.
        </p>
        <div className="mt-6 flex flex-wrap items-center gap-3">
          <Button onClick={start}>
            <Sparkles className="h-4 w-4" /> Practice Interview
          </Button>
          <span className="text-xs text-muted">
            ~ 8 minutes · powered by Vapi + Gemini
          </span>
        </div>
      </Card>
    );
  }

  if (uiState === "LOADING") {
    return (
      <Card>
        <CardTitle>Preparing your interview…</CardTitle>
        <div className="mt-4 flex items-center gap-3 text-muted">
          <Loader2 className="h-5 w-5 animate-spin text-primary" />
          Generating role-specific questions from your resume gaps.
        </div>
      </Card>
    );
  }

  if (uiState === "ERROR") {
    return (
      <Card>
        <CardTitle>Interview unavailable</CardTitle>
        <p className="mt-2 text-sm text-red-700">{errorMsg}</p>
        <div className="mt-4">
          <Button variant="outline" onClick={restart}>
            Try Again
          </Button>
        </div>
      </Card>
    );
  }

  if (uiState === "READY" && createResp) {
    const hasVoice =
      !createResp.fallback_mode && Boolean(createResp.vapi_api_key);
    return (
      <Card>
        <CardTitle>
          Mock Interview — {createResp.job_title} at {createResp.company}
        </CardTitle>
        <p className="mt-1 text-sm text-muted">
          {createResp.questions_count} targeted questions · ~8 minutes
        </p>
        <ul className="mt-4 space-y-2 text-sm">
          {(createResp.questions || []).slice(0, 5).map((q, i) => (
            <li
              key={q.question_id}
              className="flex items-start gap-2 text-foreground"
            >
              <span className="rounded-full bg-primaryBg px-2 py-0.5 text-xs font-medium text-primary">
                {i + 1}
              </span>
              <span className="text-muted">
                <span className="font-medium text-foreground">
                  [{q.category}]
                </span>{" "}
                {q.question}
              </span>
            </li>
          ))}
        </ul>
        <div className="mt-5 flex flex-wrap gap-3">
          {hasVoice ? (
            <Button onClick={startVoice}>
              <Phone className="h-4 w-4" /> Start Voice Interview
            </Button>
          ) : null}
          <Button variant="outline" onClick={startText}>
            Start Text Interview
          </Button>
        </div>
        {!hasVoice ? (
          <p className="mt-3 text-xs text-muted">
            Voice mode requires a Vapi API key on the backend. Text mode is
            fully offline and uses keyword-based scoring.
          </p>
        ) : null}
      </Card>
    );
  }

  if (uiState === "VOICE_ACTIVE") {
    return (
      <Card>
        <CardTitle>Voice interview in progress</CardTitle>
        <div className="mt-4 flex items-center gap-4">
          <div className="relative flex h-16 w-16 items-center justify-center">
            <span className="absolute inset-0 animate-ping rounded-full bg-primary opacity-30" />
            <span className="relative flex h-16 w-16 items-center justify-center rounded-full bg-primary text-white">
              <Mic className="h-7 w-7" />
            </span>
          </div>
          <div className="text-sm text-muted">
            Listening… speak naturally. Press “End Interview” when finished.
          </div>
        </div>
        <div className="mt-5 max-h-72 overflow-y-auto rounded-xl border border-border bg-bg/30 p-3">
          {messages.length === 0 ? (
            <p className="text-xs text-muted">
              Transcript will appear here as you speak.
            </p>
          ) : (
            messages.map((m, i) => (
              <div
                key={`${m.role}-${i}`}
                className={`mt-2 flex ${
                  m.role === "user" ? "justify-end" : "justify-start"
                }`}
              >
                <div
                  className={`max-w-[80%] rounded-xl px-3 py-2 text-sm ${
                    m.role === "user"
                      ? "bg-primary text-white"
                      : "bg-surface text-foreground border border-border"
                  }`}
                >
                  {m.content}
                </div>
              </div>
            ))
          )}
          <div ref={transcriptEndRef} />
        </div>
        <div className="mt-5">
          <Button variant="outline" onClick={endVoice}>
            <PhoneOff className="h-4 w-4" /> End Interview
          </Button>
        </div>
      </Card>
    );
  }

  if (uiState === "TEXT_ACTIVE" && createResp) {
    const total = createResp.questions_count;
    const current = createResp.questions?.[textIdx] as
      | InterviewQuestion
      | undefined;
    const progress = ((textIdx + 1) / total) * 100;
    const tooShort = draft.trim().length < 30;
    return (
      <Card>
        <CardTitle>
          Question {textIdx + 1} of {total}
        </CardTitle>
        <div className="mt-3 h-2 rounded-full bg-bg">
          <div
            className="h-2 rounded-full bg-primary transition-all"
            style={{ width: `${progress}%` }}
          />
        </div>
        <p className="mt-4 text-sm text-muted">
          <span className="rounded-full bg-primaryBg px-2 py-0.5 text-xs font-medium text-primary">
            {current?.category}
          </span>
        </p>
        <p className="mt-3 text-base text-foreground">{current?.question}</p>
        <textarea
          className="mt-4 w-full min-h-[140px] rounded-xl border border-border bg-bg/40 p-3 text-sm focus:border-primary focus:outline-none"
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          placeholder="Type your answer here (at least 30 characters)…"
        />
        <div className="mt-3 flex items-center justify-between">
          <span className="text-xs text-muted">
            {draft.trim().length} characters
          </span>
          <Button onClick={submitTextAnswer} disabled={tooShort}>
            {textIdx + 1 === total ? "Submit Interview" : "Next Question"}
          </Button>
        </div>
      </Card>
    );
  }

  if (uiState === "PROCESSING") {
    return (
      <Card>
        <CardTitle>Evaluating your answers…</CardTitle>
        <div className="mt-4 flex items-center gap-3 text-muted">
          <Loader2 className="h-5 w-5 animate-spin text-primary" />
          Scoring each answer and computing your overall feedback.
        </div>
      </Card>
    );
  }

  if (uiState === "RESULTS" && results) {
    return (
      <Card>
        <CardTitle>Your interview results</CardTitle>
        <ResultsBody data={results} onRestart={restart} />
      </Card>
    );
  }

  return null;
}

function ResultsBody({
  data,
  onRestart,
}: {
  data: CompleteInterviewResponse;
  onRestart: () => void;
}) {
  const radius = 64;
  const circumference = 2 * Math.PI * radius;
  const ratio = Math.min(1, Math.max(0, data.overall_score / 100));
  const offset = circumference * (1 - ratio);
  return (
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
        <div className="flex-1 text-sm text-foreground">
          {data.overall_feedback}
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
        <Button onClick={onRestart}>
          <Sparkles className="h-4 w-4" /> Try Again
        </Button>
        <Button variant="outline" onClick={onRestart}>
          <MicOff className="h-4 w-4" /> Practice Another Role
        </Button>
      </div>
    </div>
  );
}
