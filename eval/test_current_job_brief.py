from datetime import datetime, timezone

from harness.runner import get_next_task
from schemas.application import Application
from schemas.job import Job
from tools.create_application import create_application
from tools.create_candidate import create_candidate
from tools.create_job import create_job
from tools.get_current_job_brief import get_current_job_brief
from tools.load_state import load_state
from tools.record_application_submission import record_application_submission
from tools.start_application_preparation import start_application_preparation
from tools.submit_analyze_job_bundle import submit_analyze_job_bundle
from tools.submit_resume_suggestions import submit_resume_suggestions
from tools.update_application_status import update_application_status
from views.current_job_brief import format_current_job_response


def _setup_complete_job(tmp_path, status="applied"):
    create_candidate(tmp_path, {
        "profile": {"target_role": "AI PM"},
        "experiences": [{"experience_id": "exp-1", "text": "Built evaluation workflows."}],
        "evidence": [{"evidence_id": "ev-1", "experience_id": "exp-1", "type": "achievement", "statement": "Built evaluation workflows.", "skills": ["evaluation"], "source": "resume"}],
    })
    create_job(tmp_path, Job("job-brief", 1, "Example", "AI PM", "Own evaluation workflows.", "now"))
    submit_analyze_job_bundle(tmp_path, "job-brief", {"jd_analysis": {"job_id": "job-brief", "role_summary": "Owns evaluation.", "requirements": [
        {"requirement_id": "req-strong", "category": "experience", "description": "Evaluation workflow delivery", "importance": "high", "evidence_expected": "Delivery evidence"},
        {"requirement_id": "req-gap", "category": "skill", "description": "Python", "importance": "medium", "evidence_expected": "Python evidence"},
    ]}, "evidence_match": {"job_id": "job-brief", "matches": [
        {"requirement_id": "req-strong", "status": "Strong", "evidence_ids": ["ev-1"], "reason": "Confirmed delivery evidence."},
        {"requirement_id": "req-gap", "status": "Missing", "evidence_ids": [], "reason": "No confirmed evidence."},
    ]}})
    now = datetime.now(timezone.utc).isoformat()
    create_application(tmp_path, Application("app-brief", "job-brief", "preparing", now, now))
    submit_resume_suggestions(tmp_path, "job-brief", {"job_id": "job-brief", "suggestions": [
        {"experience_id": "exp-1", "action": "emphasize", "original_text": "Built evaluation workflows.", "suggested_text": "Emphasize evaluation workflow delivery.", "supporting_evidence_ids": ["ev-1"], "target_requirement_ids": ["req-strong"]},
    ]})
    if status == "applied":
        update_application_status(tmp_path, "app-brief", "applied")


def test_status_query_reuses_existing_artifacts_without_a_run_action(tmp_path):
    _setup_complete_job(tmp_path)
    state = load_state(tmp_path)
    brief = get_current_job_brief(tmp_path, "job-brief")
    response = format_current_job_response(brief)

    assert get_next_task(state, "job-brief")["action"] == "NO_ACTION"
    assert brief.application_status == "applied"
    assert (brief.strong_count, brief.partial_count, brief.evidence_insufficient_count) == (1, 0, 1)
    assert brief.top_strengths == ["Evaluation workflow delivery"]
    assert brief.top_gaps == ["Python"]
    assert brief.resume_focus == ["Emphasize evaluation workflow delivery."]
    assert "结果" in response and "洞察" in response and "行动" in response


def test_submission_transition_returns_brief_without_a_new_semantic_action(tmp_path):
    _setup_complete_job(tmp_path, status="preparing")
    brief = record_application_submission(tmp_path, "app-brief")
    state = load_state(tmp_path)

    assert get_next_task(state, "job-brief")["action"] == "NO_ACTION"
    assert brief.application_status == "applied"
    assert "等待招聘反馈" in format_current_job_response(brief)


def test_explicit_apply_reuses_preparing_application_and_valid_resume(tmp_path):
    _setup_complete_job(tmp_path, status="preparing")
    result = start_application_preparation(tmp_path, "job-brief")
    assert result["application"]["status"] == "preparing"
    assert result["next_task"]["action"] == "WAIT_FOR_APPLICATION_CONFIRMATION"
    assert len(load_state(tmp_path)["applications"]) == 1
