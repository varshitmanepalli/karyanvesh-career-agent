"""Interview service — question generation, answer evaluation, scoring."""

from __future__ import annotations

import json
import logging
from typing import List, Tuple

from ..config import settings
from ..models.interview import (
    InterviewEvaluation,
    InterviewQuestion,
)

logger = logging.getLogger(__name__)


QUESTION_DISTRIBUTION = {
    "behavioral": 2,
    "technical": 2,
    "gap-based": 1,
}


class InterviewService:
    """Generates role-aware interview questions and evaluates answers."""

    async def generate_questions(
        self,
        job_title: str,
        job_description: str,
        required_skills: List[str],
        missing_skills: List[str],
        years_experience: int,
        current_title: str,
    ) -> List[InterviewQuestion]:
        """Return 5 targeted questions, with a deterministic fallback."""
        if settings.gemini_api_key:
            try:
                return await self._generate_with_gemini(
                    job_title,
                    job_description,
                    required_skills,
                    missing_skills,
                    years_experience,
                    current_title,
                )
            except Exception as exc:  # pragma: no cover - network path
                logger.warning("Gemini question generation failed: %s", exc)
        return self._generate_fallback_questions(
            job_title, required_skills, missing_skills
        )

    async def _generate_with_gemini(
        self,
        job_title: str,
        job_description: str,
        required_skills: List[str],
        missing_skills: List[str],
        years_experience: int,
        current_title: str,
    ) -> List[InterviewQuestion]:
        import google.generativeai as genai  # pragma: no cover - network path

        genai.configure(api_key=settings.gemini_api_key)
        model = genai.GenerativeModel("gemini-2.0-flash-exp")

        gap_skill = missing_skills[0] if missing_skills else "leadership"
        prompt = (
            "You are an expert technical interviewer at a top tech company.\n"
            f"Generate exactly 5 interview questions for: {job_title}\n\n"
            "Candidate background:\n"
            f"- Current title: {current_title}\n"
            f"- Years of experience: {years_experience}\n"
            f"- Missing skills: {', '.join(missing_skills[:5]) or 'None'}\n"
            f"- Required skills: {', '.join(required_skills[:8])}\n\n"
            "Distribution (strict):\n"
            "- 2 behavioral (STAR format)\n"
            f"- 2 technical (specific to {job_title})\n"
            f"- 1 gap-based (target: {gap_skill})\n\n"
            "Return ONLY a JSON array. No markdown. Schema:\n"
            "[{\"question\": \"...\", \"category\": \"behavioral|technical|gap-based\","
            " \"expected_keywords\": [\"k1\", \"k2\"]}]"
        )

        response = model.generate_content(prompt)
        raw = response.text.strip()
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        data = json.loads(raw.strip())
        return [
            InterviewQuestion(
                question=q["question"],
                category=q.get("category", "technical"),
                expected_keywords=q.get("expected_keywords", []),
            )
            for q in data[:5]
        ]

    def _generate_fallback_questions(
        self,
        job_title: str,
        required_skills: List[str],
        missing_skills: List[str],
    ) -> List[InterviewQuestion]:
        primary_skill = required_skills[0] if required_skills else "software development"
        secondary_skill = (
            required_skills[1] if len(required_skills) > 1 else "cloud infrastructure"
        )
        gap_skill = missing_skills[0] if missing_skills else "system design"

        return [
            InterviewQuestion(
                question=(
                    f"Tell me about a challenging project where you demonstrated "
                    f"strong {primary_skill} skills. What was your specific "
                    f"contribution and what did you learn?"
                ),
                category="behavioral",
                expected_keywords=[
                    "challenge",
                    "solution",
                    "impact",
                    "learned",
                    primary_skill,
                ],
            ),
            InterviewQuestion(
                question=(
                    "Describe a situation where you had to work under significant "
                    "pressure or tight deadlines. How did you prioritize and what "
                    "was the outcome?"
                ),
                category="behavioral",
                expected_keywords=[
                    "prioritize",
                    "deadline",
                    "outcome",
                    "team",
                    "communication",
                ],
            ),
            InterviewQuestion(
                question=(
                    f"Walk me through how you would design a scalable system for a "
                    f"{job_title} role. What technologies and patterns would you "
                    "choose?"
                ),
                category="technical",
                expected_keywords=[
                    "scalable",
                    "architecture",
                    "trade-offs",
                    "performance",
                ],
            ),
            InterviewQuestion(
                question=(
                    f"What is your experience with {secondary_skill}? Give me a "
                    "concrete example of how you've used it in production."
                ),
                category="technical",
                expected_keywords=[
                    "production",
                    "scale",
                    "monitoring",
                    "debugging",
                ],
            ),
            InterviewQuestion(
                question=(
                    f"This role requires strong {gap_skill} skills. Walk me through "
                    "your experience with it and how you've been developing this area."
                ),
                category="gap-based",
                expected_keywords=[
                    gap_skill,
                    "learning",
                    "practice",
                    "project",
                ],
            ),
        ]

    def build_vapi_assistant_config(
        self,
        interview_session_id: str,
        job_title: str,
        company: str,
        questions: List[InterviewQuestion],
        webhook_url: str,
    ) -> dict:
        """Build the Vapi assistant config consumed by the Web SDK."""
        questions_text = "\n".join(
            f"{i + 1}. [{q.category.upper()}] {q.question}"
            for i, q in enumerate(questions)
        )

        system_prompt = (
            f"You are a professional interviewer conducting a mock interview for "
            f"the position of {job_title} at {company}.\n\n"
            "Your goal is to help the candidate practice and improve. Be "
            "encouraging but honest.\n\n"
            "Interview structure:\n"
            f"1. Brief welcome (say \"Welcome to your mock interview for "
            f"{job_title}. I'll ask you 5 questions. Take your time and answer "
            "naturally. Let's begin.\")\n"
            "2. Ask each question one at a time. Wait for the full answer.\n"
            "3. After each answer, give a brief one-sentence acknowledgment.\n"
            "4. After all 5 questions, say: \"That concludes our mock interview. "
            "You did well. Your detailed feedback will appear on screen shortly. "
            "Good luck!\"\n\n"
            f"Questions to ask (in order):\n{questions_text}\n\n"
            "Rules:\n"
            "- Never skip a question\n"
            "- Never reveal the expected keywords\n"
            "- If the candidate goes off-topic, gently redirect\n"
            "- Keep a professional, warm tone\n"
            "- Do not invent questions — only ask the 5 listed above"
        )

        first_message = (
            f"Welcome to your mock interview for {job_title}. "
            "I'll ask you 5 questions. Take your time and answer naturally. "
            "Let's begin."
        )

        return {
            "name": f"KaryAnvesh Interviewer — {job_title}",
            "firstMessage": first_message,
            "model": {
                "provider": "google",
                "model": "gemini-2.0-flash-exp",
                "systemPrompt": system_prompt,
                "temperature": 0.4,
            },
            "voice": {
                "provider": "playht",
                "voiceId": "jennifer",
            },
            "transcriber": {
                "provider": "deepgram",
                "model": "nova-2",
                "language": "en-US",
            },
            "endCallMessage": (
                "That concludes our mock interview. Your feedback will appear "
                "on screen shortly. Good luck!"
            ),
            "serverUrl": webhook_url,
            "serverUrlSecret": interview_session_id,
            "metadata": {
                "interview_session_id": interview_session_id,
            },
        }

    async def evaluate_answers(
        self,
        questions: List[InterviewQuestion],
        messages: list,
    ) -> List[InterviewEvaluation]:
        """Pair user answers with questions in order and score each one."""
        user_messages = [m for m in messages if m.get("role") == "user"]
        evaluations: List[InterviewEvaluation] = []

        for i, question in enumerate(questions):
            answer = user_messages[i]["content"] if i < len(user_messages) else ""
            if settings.gemini_api_key and answer:
                try:
                    evaluations.append(
                        await self._evaluate_with_gemini(question, answer)
                    )
                    continue
                except Exception as exc:  # pragma: no cover - network path
                    logger.warning("Gemini evaluation failed: %s", exc)
            evaluations.append(self._evaluate_with_keywords(question, answer))

        return evaluations

    async def _evaluate_with_gemini(
        self, question: InterviewQuestion, answer: str
    ) -> InterviewEvaluation:
        import google.generativeai as genai  # pragma: no cover - network path

        genai.configure(api_key=settings.gemini_api_key)
        model = genai.GenerativeModel("gemini-2.0-flash-exp")

        prompt = (
            "Evaluate this interview answer. Return ONLY valid JSON, no markdown.\n\n"
            f"Question: {question.question}\n"
            f"Category: {question.category}\n"
            f"Expected keywords: {', '.join(question.expected_keywords)}\n"
            f"Candidate answer: {answer}\n\n"
            "Return: {\"score\": <0-10 int>, \"feedback\": \"...\","
            " \"missed_keywords\": [\"k\"]}"
        )

        response = model.generate_content(prompt)
        raw = response.text.strip()
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        data = json.loads(raw.strip())
        return InterviewEvaluation(
            question_id=question.question_id,
            question=question.question,
            user_answer=answer,
            score=max(0, min(10, int(data.get("score", 5)))),
            feedback=data.get("feedback", "Good attempt."),
            missed_keywords=data.get("missed_keywords", []),
        )

    def _evaluate_with_keywords(
        self, question: InterviewQuestion, answer: str
    ) -> InterviewEvaluation:
        """Deterministic scoring fallback — no API key needed."""
        if not answer:
            return InterviewEvaluation(
                question_id=question.question_id,
                question=question.question,
                user_answer="",
                score=0,
                feedback="No answer provided for this question.",
                missed_keywords=list(question.expected_keywords),
            )

        answer_lower = answer.lower()
        matched = [
            kw for kw in question.expected_keywords if kw.lower() in answer_lower
        ]
        missed = [
            kw for kw in question.expected_keywords if kw.lower() not in answer_lower
        ]
        ratio = len(matched) / max(len(question.expected_keywords), 1)
        score = min(10, max(1, int(ratio * 10)))

        if score >= 8:
            feedback = "Strong answer — you covered the key concepts well."
        elif score >= 5:
            feedback = (
                f"Good attempt. Consider elaborating on: {', '.join(missed[:2])}."
            )
        else:
            feedback = (
                f"Your answer could be stronger. Focus on: {', '.join(missed[:3])}."
            )

        return InterviewEvaluation(
            question_id=question.question_id,
            question=question.question,
            user_answer=answer,
            score=score,
            feedback=feedback,
            missed_keywords=missed,
        )

    def compute_overall_score(
        self, evaluations: List[InterviewEvaluation]
    ) -> Tuple[int, str]:
        """Compute 0-100 overall score and a feedback summary."""
        if not evaluations:
            return 0, "No answers recorded."
        avg = sum(e.score for e in evaluations) / len(evaluations)
        overall = int(avg * 10)

        if overall >= 80:
            feedback = (
                "Excellent performance. You demonstrated strong communication "
                "and technical depth. You're well-prepared for this role."
            )
        elif overall >= 60:
            feedback = (
                "Solid performance with room to grow. Review the feedback on "
                "individual questions — focusing on the gap-based question will "
                "have the most impact."
            )
        elif overall >= 40:
            feedback = (
                "Fair attempt. Several answers lacked specific examples or "
                "technical depth. Practice using the STAR method for behavioral "
                "questions."
            )
        else:
            feedback = (
                "This role may need more preparation. Review the missing skills "
                "identified in your ATS analysis and practice articulating your "
                "experience more concretely."
            )

        return overall, feedback


interview_service = InterviewService()
