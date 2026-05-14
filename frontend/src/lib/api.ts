import type {
  CareerAnalysis,
  CareerReport,
  CompleteInterviewResponse,
  CreateInterviewResponse,
  InterviewMessage,
  InterviewSession,
  UploadResponse,
} from "./types";

export const API_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

async function handle<T>(res: Response): Promise<T> {
  if (!res.ok && res.status !== 202) {
    const text = await res.text().catch(() => "");
    throw new Error(`API ${res.status}: ${text || res.statusText}`);
  }
  return (await res.json()) as T;
}

export async function uploadResume(file: File): Promise<UploadResponse> {
  const form = new FormData();
  form.append("file", file);
  const res = await fetch(`${API_URL}/api/resume/upload`, {
    method: "POST",
    body: form,
  });
  return handle<UploadResponse>(res);
}

export async function getAnalysis(
  sessionId: string
): Promise<CareerAnalysis | { session_id: string; status: string }> {
  const res = await fetch(`${API_URL}/api/analysis/${sessionId}`);
  return handle(res);
}

export async function getReport(
  sessionId: string
): Promise<CareerReport | { session_id: string; status: string }> {
  const res = await fetch(`${API_URL}/api/report/${sessionId}`);
  return handle(res);
}

export async function createInterview(
  analysisSessionId: string,
  jobIndex = 0
): Promise<CreateInterviewResponse> {
  const res = await fetch(`${API_URL}/api/interview/create`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      analysis_session_id: analysisSessionId,
      job_index: jobIndex,
    }),
  });
  return handle<CreateInterviewResponse>(res);
}

export async function getInterview(
  sessionId: string
): Promise<InterviewSession> {
  const res = await fetch(`${API_URL}/api/interview/${sessionId}`);
  return handle<InterviewSession>(res);
}

export async function completeInterview(
  sessionId: string,
  messages: InterviewMessage[]
): Promise<CompleteInterviewResponse> {
  const res = await fetch(`${API_URL}/api/interview/${sessionId}/complete`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ messages }),
  });
  return handle<CompleteInterviewResponse>(res);
}
