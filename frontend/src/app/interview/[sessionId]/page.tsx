"use client";

import { useSearchParams, useParams } from "next/navigation";
import Link from "next/link";
import { Mic } from "lucide-react";
import { MockInterviewCard } from "@/components/MockInterviewCard";

export default function InterviewSessionPage() {
  const params = useParams<{ sessionId: string }>();
  const searchParams = useSearchParams();
  const sessionId = params?.sessionId as string;
  const rawIndex = searchParams?.get("job") ?? "0";
  const jobIndex = Number.isFinite(Number(rawIndex)) ? Number(rawIndex) : 0;

  return (
    <main className="mx-auto flex min-h-screen max-w-3xl flex-col gap-6 px-6 py-12">
      <Link
        href={`/results/${sessionId}`}
        className="text-sm text-muted hover:text-primary"
      >
        ← Back to results
      </Link>
      <header className="flex items-center gap-3">
        <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary text-white">
          <Mic className="h-5 w-5" />
        </span>
        <div>
          <h1 className="text-2xl font-semibold">Mock Interview</h1>
          <p className="text-sm text-muted">
            Practice for your top-matched role with real-time feedback.
          </p>
        </div>
      </header>
      <MockInterviewCard
        analysisSessionId={sessionId}
        jobIndex={jobIndex}
      />
    </main>
  );
}
