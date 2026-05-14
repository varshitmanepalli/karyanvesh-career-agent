"""Interview service tests — fully offline, no API keys required."""

from __future__ import annotations

from app.models.interview import InterviewEvaluation, InterviewQuestion
from app.services.interview_service import interview_service


def test_generate_fallback_questions_returns_exactly_five():
    qs = interview_service._generate_fallback_questions(
        "Senior Backend Engineer", ["Python", "Kubernetes"], ["Rust"]
    )
    assert len(qs) == 5
    for q in qs:
        assert isinstance(q, InterviewQuestion)
        assert q.question


def test_fallback_questions_have_categories():
    qs = interview_service._generate_fallback_questions(
        "ML Engineer", ["Python", "PyTorch"], ["LLMs"]
    )
    categories = [q.category for q in qs]
    assert categories.count("behavioral") == 2
    assert categories.count("technical") == 2
    assert categories.count("gap-based") == 1


def test_fallback_question_targets_top_missing_skill():
    qs = interview_service._generate_fallback_questions(
        "ML Engineer", ["Python"], ["LangChain", "Vector DBs"]
    )
    gap_q = next(q for q in qs if q.category == "gap-based")
    assert "LangChain" in gap_q.question


def test_evaluate_with_keywords_full_match_scores_high():
    q = InterviewQuestion(
        question="Tell me about ownership.",
        category="behavioral",
        expected_keywords=["impact", "outcome", "team"],
    )
    answer = "I drove impact on my team and the outcome was clear."
    result = interview_service._evaluate_with_keywords(q, answer)
    assert result.score >= 8
    assert result.missed_keywords == []


def test_evaluate_with_keywords_no_match_scores_low():
    q = InterviewQuestion(
        question="Tell me about a system you designed.",
        category="technical",
        expected_keywords=["scalable", "architecture", "trade-offs"],
    )
    answer = "I enjoy reading novels in my spare time."
    result = interview_service._evaluate_with_keywords(q, answer)
    assert result.score <= 3
    assert "scalable" in result.missed_keywords


def test_evaluate_with_keywords_empty_answer():
    q = InterviewQuestion(
        question="Why this role?",
        category="behavioral",
        expected_keywords=["mission", "growth"],
    )
    result = interview_service._evaluate_with_keywords(q, "")
    assert result.score == 0
    assert "No answer" in result.feedback
    assert result.missed_keywords == ["mission", "growth"]


def test_compute_overall_score_perfect():
    evals = [
        InterviewEvaluation(
            question_id=str(i),
            question="q",
            user_answer="a",
            score=10,
            feedback="great",
        )
        for i in range(5)
    ]
    overall, feedback = interview_service.compute_overall_score(evals)
    assert overall == 100
    assert "Excellent" in feedback


def test_compute_overall_score_zero():
    evals = [
        InterviewEvaluation(
            question_id=str(i),
            question="q",
            user_answer="",
            score=0,
            feedback="none",
        )
        for i in range(5)
    ]
    overall, feedback = interview_service.compute_overall_score(evals)
    assert overall == 0
    assert "may need more preparation" in feedback


def test_compute_overall_score_mid():
    evals = [
        InterviewEvaluation(
            question_id=str(i),
            question="q",
            user_answer="a",
            score=5,
            feedback="ok",
        )
        for i in range(5)
    ]
    overall, feedback = interview_service.compute_overall_score(evals)
    assert overall == 50
    assert "Fair attempt" in feedback


def test_compute_overall_score_empty_returns_zero():
    overall, feedback = interview_service.compute_overall_score([])
    assert overall == 0
    assert "No answers" in feedback


def test_build_vapi_config_structure():
    qs = interview_service._generate_fallback_questions(
        "Software Engineer", ["Python"], ["Go"]
    )
    cfg = interview_service.build_vapi_assistant_config(
        interview_session_id="sess-1",
        job_title="Software Engineer",
        company="Acme",
        questions=qs,
        webhook_url="https://example.com/api/interview/webhook",
    )
    for key in ("name", "firstMessage", "model", "voice", "transcriber"):
        assert key in cfg
    assert cfg["model"]["provider"] == "google"
    assert cfg["voice"]["provider"] == "playht"
    assert cfg["transcriber"]["provider"] == "deepgram"
    assert cfg["serverUrl"].endswith("/api/interview/webhook")
    assert cfg["metadata"]["interview_session_id"] == "sess-1"


def test_build_vapi_config_contains_all_questions():
    qs = interview_service._generate_fallback_questions(
        "Software Engineer", ["Python"], ["Go"]
    )
    cfg = interview_service.build_vapi_assistant_config(
        interview_session_id="sess-2",
        job_title="Software Engineer",
        company="Acme",
        questions=qs,
        webhook_url="https://example.com/webhook",
    )
    prompt = cfg["model"]["systemPrompt"]
    for q in qs:
        assert q.question in prompt


def test_generate_questions_uses_fallback_without_api_key(monkeypatch):
    from app import config as cfg_module

    monkeypatch.setattr(cfg_module.settings, "gemini_api_key", "")
    import asyncio

    qs = asyncio.run(
        interview_service.generate_questions(
            job_title="DevOps Engineer",
            job_description="...",
            required_skills=["Terraform"],
            missing_skills=["AWS"],
            years_experience=4,
            current_title="SRE",
        )
    )
    assert len(qs) == 5


def test_evaluate_answers_pairs_in_order():
    import asyncio

    qs = [
        InterviewQuestion(
            question=f"Q{i}", category="technical", expected_keywords=["alpha"]
        )
        for i in range(3)
    ]
    messages = [
        {"role": "assistant", "content": "ask q0"},
        {"role": "user", "content": "alpha was the answer"},
        {"role": "assistant", "content": "ask q1"},
        {"role": "user", "content": "no keyword here"},
        {"role": "assistant", "content": "ask q2"},
        {"role": "user", "content": "alpha and beta"},
    ]
    evals = asyncio.run(interview_service.evaluate_answers(qs, messages))
    assert len(evals) == 3
    assert evals[0].score >= 5
    assert evals[1].score <= 3
    assert evals[2].score >= 5
