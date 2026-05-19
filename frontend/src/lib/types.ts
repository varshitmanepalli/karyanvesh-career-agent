export interface JobMatch {
  job_title: string;
  company: string;
  match_score: number;
  matched_skills: string[];
  missing_skills: string[];
  recommendation: string;
}

export interface ATSResult {
  session_id: string;
  top_matches: JobMatch[];
  overall_ats_score: number;
}

export interface CareerScore {
  total: number;
  breakdown: Record<string, number>;
  percentile: number;
  grade: string;
  label: string;
}

export interface DisplacementRisk {
  score: number;
  risk_level: "Low" | "Medium" | "High" | "Critical";
  top_automation_threats: string[];
  protective_skills: string[];
  timeline_years: number;
}

export interface LearningPath {
  skill: string;
  platform: string;
  course_name: string;
  duration_weeks: number;
  priority: string;
  why: string;
}

export interface ReskillingPlan {
  top_skills_to_learn: string[];
  learning_paths: LearningPath[];
  estimated_score_improvement: number;
  ninety_day_plan: string[];
}

export interface AgentTraceStep {
  agent: string;
  action: string;
  tool_called: string | null;
  tool_input_summary: string;
  tool_output_summary: string;
  reasoning: string;
}

export interface MarketInsights {
  top_matching_jobs?: Array<Record<string, unknown>>;
  most_demanded_titles?: string[];
  prior_session_found?: boolean;
  query_used?: Record<string, unknown>;
}

export interface CareerAnalysis {
  session_id: string;
  ats_result: ATSResult;
  career_score: CareerScore;
  displacement_risk: DisplacementRisk;
  reskilling_plan: ReskillingPlan;
  agent_trace?: AgentTraceStep[];
  market_insights?: MarketInsights;
  agent_backend?: string;
}

export interface ParsedResume {
  name: string;
  email: string;
  phone: string;
  current_title: string;
  years_of_experience: number;
  skills: string[];
  certifications: string[];
}

export interface CareerReport {
  session_id: string;
  parsed_resume: ParsedResume;
  analysis: CareerAnalysis;
  markdown: string;
  status: string;
  created_at: string;
}

export interface UploadResponse {
  session_id: string;
  status: "processing" | "complete";
  parsed_resume: ParsedResume;
}

export interface InterviewQuestion {
  question_id: string;
  question: string;
  category: "behavioral" | "technical" | "situational" | "gap-based";
  expected_keywords: string[];
}

export interface InterviewMessage {
  role: "assistant" | "user";
  content: string;
  timestamp?: string;
}

export interface InterviewEvaluation {
  question_id: string;
  question: string;
  user_answer: string;
  score: number;
  feedback: string;
  missed_keywords: string[];
}

export interface InterviewSession {
  session_id: string;
  analysis_session_id: string;
  job_title: string;
  company: string;
  questions: InterviewQuestion[];
  messages: InterviewMessage[];
  evaluations: InterviewEvaluation[];
  overall_score: number | null;
  overall_feedback: string | null;
  vapi_call_id: string | null;
  status: "created" | "in_progress" | "completed" | "error";
  created_at: string;
  completed_at: string | null;
}

export interface CreateInterviewResponse {
  session_id: string;
  job_title: string;
  company: string;
  questions_count: number;
  questions: InterviewQuestion[];
  vapi_config: Record<string, unknown>;
  vapi_api_key: string;
  fallback_mode: boolean;
}

export interface CompleteInterviewResponse {
  session_id: string;
  overall_score: number;
  overall_feedback: string;
  evaluations: InterviewEvaluation[];
}
