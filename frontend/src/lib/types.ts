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

export interface CareerAnalysis {
  session_id: string;
  ats_result: ATSResult;
  career_score: CareerScore;
  displacement_risk: DisplacementRisk;
  reskilling_plan: ReskillingPlan;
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
