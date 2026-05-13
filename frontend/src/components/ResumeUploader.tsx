"use client";

import { useCallback, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { FileText, Loader2, UploadCloud, AlertTriangle } from "lucide-react";
import { Button } from "@/components/ui/button";
import { uploadResume, getAnalysis } from "@/lib/api";

const STEPS = [
  "Reading your PDF…",
  "Parsing experience and skills…",
  "Running ATS match against 50 jobs…",
  "Computing your career score…",
  "Assessing AI displacement risk…",
  "Drafting your reskilling plan…",
  "Synthesising your final report…",
];

const MAX_BYTES = 5 * 1024 * 1024;

export default function ResumeUploader() {
  const router = useRouter();
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [stepIdx, setStepIdx] = useState(0);
  const [fileName, setFileName] = useState<string | null>(null);

  const advanceSteps = useCallback(() => {
    let idx = 0;
    const interval = setInterval(() => {
      idx = Math.min(idx + 1, STEPS.length - 1);
      setStepIdx(idx);
    }, 1800);
    return () => clearInterval(interval);
  }, []);

  const pollUntilDone = useCallback(async (sessionId: string) => {
    const deadline = Date.now() + 120_000;
    while (Date.now() < deadline) {
      try {
        const result = (await getAnalysis(sessionId)) as {
          session_id?: string;
          status?: string;
        };
        if (!result.status) {
          return;
        }
      } catch {
        // Treat network errors as transient and retry.
      }
      await new Promise((r) => setTimeout(r, 2000));
    }
  }, []);

  const handleFile = useCallback(
    async (file: File) => {
      setError(null);
      if (!file.name.toLowerCase().endsWith(".pdf")) {
        setError("Please upload a PDF file.");
        return;
      }
      if (file.size > MAX_BYTES) {
        setError("Files must be 5MB or smaller.");
        return;
      }
      setFileName(file.name);
      setBusy(true);
      setStepIdx(0);
      const stopAdvance = advanceSteps();
      try {
        const res = await uploadResume(file);
        await pollUntilDone(res.session_id);
        stopAdvance();
        router.push(`/results/${res.session_id}`);
      } catch (err) {
        stopAdvance();
        setBusy(false);
        setError(
          err instanceof Error
            ? err.message
            : "Something went wrong uploading your resume."
        );
      }
    },
    [advanceSteps, pollUntilDone, router]
  );

  const onDrop = (e: React.DragEvent<HTMLLabelElement>) => {
    e.preventDefault();
    setDragging(false);
    const file = e.dataTransfer.files?.[0];
    if (file) void handleFile(file);
  };

  return (
    <div className="flex flex-col gap-6">
      <label
        htmlFor="resume-input"
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={onDrop}
        className={`flex flex-col items-center justify-center gap-3 rounded-2xl border-2 border-dashed bg-surface p-12 text-center transition-colors ${
          dragging ? "border-primary bg-primaryBg" : "border-border"
        } ${busy ? "pointer-events-none opacity-70" : "cursor-pointer hover:border-primary"}`}
      >
        <span className="flex h-14 w-14 items-center justify-center rounded-2xl bg-primaryBg text-primary">
          <UploadCloud className="h-7 w-7" />
        </span>
        <div className="space-y-1">
          <p className="text-base font-medium text-foreground">
            Drag and drop your resume PDF
          </p>
          <p className="text-sm text-muted">or click to browse · max 5MB</p>
        </div>
        {fileName ? (
          <div className="mt-2 inline-flex items-center gap-2 rounded-xl border border-border bg-bg px-3 py-2 text-sm">
            <FileText className="h-4 w-4 text-primary" /> {fileName}
          </div>
        ) : null}
        <input
          id="resume-input"
          ref={inputRef}
          type="file"
          accept="application/pdf"
          className="hidden"
          onChange={(e) => {
            const file = e.target.files?.[0];
            if (file) void handleFile(file);
          }}
          disabled={busy}
        />
      </label>

      {error ? (
        <div className="flex items-start gap-3 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          <AlertTriangle className="mt-0.5 h-4 w-4" />
          <span>{error}</span>
        </div>
      ) : null}

      {busy ? (
        <div className="rounded-2xl border border-border bg-surface p-6">
          <div className="flex items-center gap-3">
            <Loader2 className="h-5 w-5 animate-spin text-primary" />
            <p className="text-sm font-medium text-foreground">
              Analyzing your resume…
            </p>
          </div>
          <ol className="mt-4 space-y-2 text-sm">
            {STEPS.map((step, idx) => (
              <li
                key={step}
                className={`flex items-center gap-2 ${
                  idx <= stepIdx ? "text-foreground" : "text-muted"
                }`}
              >
                <span
                  className={`inline-block h-2 w-2 rounded-full ${
                    idx < stepIdx
                      ? "bg-primary"
                      : idx === stepIdx
                      ? "bg-primary animate-pulse"
                      : "bg-border"
                  }`}
                />
                {step}
              </li>
            ))}
          </ol>
        </div>
      ) : (
        <div className="flex justify-center">
          <Button
            onClick={() => inputRef.current?.click()}
            disabled={busy}
            size="lg"
          >
            Choose a PDF
          </Button>
        </div>
      )}
    </div>
  );
}
