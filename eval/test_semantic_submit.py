import pytest
from datetime import datetime, timezone
from harness.runner import get_next_task
from schemas.application import Application
from schemas.job import Job
from schemas.resume_suggestions import ResumeSuggestion, ResumeSuggestions
from tools.create_application import create_application
from tools.create_candidate import create_candidate
from tools.create_job import create_job
from tools.load_state import load_state
from tools.submit_evidence_match import submit_evidence_match
from tools.submit_analyze_job_bundle import submit_analyze_job_bundle
from tools.submit_jd_analysis import submit_jd_analysis
from tools.submit_resume_suggestions import submit_resume_suggestions


def create_test_candidate(tmp_path):
    create_candidate(tmp_path, {"profile": {}, "experiences": [{"experience_id": "exp-1", "text": "Built structured output validation."}], "evidence": [{"evidence_id": "ev-1", "experience_id": "exp-1", "type": "achievement", "statement": "Built structured output validation.", "skills": ["structured output"], "source": "resume"}]})


def setup_state(tmp_path, *, with_candidate=True):
    if with_candidate:
        create_test_candidate(tmp_path)
    create_job(tmp_path, Job("job-1", 1, "Example", "PM", "Own structured output workflows.", "now"))


def jd_result():
    return {"job_id": "job-1", "role_summary": "Owns structured workflows.", "requirements": [{"requirement_id": "req-1", "category": "experience", "description": "Structured output delivery", "importance": "high", "evidence_expected": "Examples of structured output work"}]}


def evidence_result(evidence_id="ev-1"):
    return {"job_id": "job-1", "matches": [{"requirement_id": "req-1", "status": "Partial", "evidence_ids": [evidence_id], "reason": "Confirmed evidence is relevant but does not prove all delivery scope."}]}


def test_harness_returns_jd_task_input_without_api_key_or_model_call(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    setup_state(tmp_path)
    task = get_next_task(load_state(tmp_path), job_id="job-1")
    assert task["action"] == "RUN_ANALYZE_JOB_BUNDLE"
    assert task["semantic_calls_required"] == 1
    assert task["input"]["job"] == {"job_id": "job-1", "company": "Example", "title": "PM", "jd_text": "Own structured output workflows."}


def test_candidate_backed_bundle_cannot_be_split_into_legacy_submissions(tmp_path):
    setup_state(tmp_path)
    assert get_next_task(load_state(tmp_path), job_id="job-1")["action"] == "RUN_ANALYZE_JOB_BUNDLE"
    with pytest.raises(ValueError, match="not the current Harness action"):
        submit_jd_analysis(tmp_path, "job-1", jd_result())
    assert load_state(tmp_path)["artifacts"] == []

    submit_analyze_job_bundle(tmp_path, "job-1", {"jd_analysis": jd_result(), "evidence_match": evidence_result()})
    task = get_next_task(load_state(tmp_path), job_id="job-1")
    assert task["action"] != "RUN_EVIDENCE_MATCH"
    assert "semantic_calls_required" not in task


def test_legacy_job_only_jd_analysis_can_continue_after_candidate_initialization(tmp_path):
    setup_state(tmp_path, with_candidate=False)
    artifact = submit_jd_analysis(tmp_path, "job-1", jd_result())
    assert artifact.input_refs == {"job_version": 1}
    create_test_candidate(tmp_path)
    assert get_next_task(load_state(tmp_path), job_id="job-1")["action"] == "RUN_EVIDENCE_MATCH"
    with pytest.raises(ValueError, match="not the current Harness action"):
        submit_jd_analysis(tmp_path, "job-1", jd_result())


def test_invalid_jd_schema_does_not_save(tmp_path):
    setup_state(tmp_path, with_candidate=False)
    with pytest.raises(ValueError, match="JDAnalysis must contain"):
        submit_jd_analysis(tmp_path, "job-1", {"job_id": "job-1"})
    assert load_state(tmp_path)["artifacts"] == []


def test_invalid_evidence_reference_fails_grounding_and_is_not_saved(tmp_path):
    setup_state(tmp_path, with_candidate=False)
    submit_jd_analysis(tmp_path, "job-1", jd_result())
    create_test_candidate(tmp_path)
    with pytest.raises(ValueError, match="unknown evidence IDs"):
        submit_evidence_match(tmp_path, "job-1", evidence_result("not-real"))
    assert not load_state(tmp_path)["artifacts"][-1]["artifact_type"] == "evidence_match"


def test_resume_submit_keeps_traceability_rules(tmp_path):
    setup_state(tmp_path, with_candidate=False)
    submit_jd_analysis(tmp_path, "job-1", jd_result())
    create_test_candidate(tmp_path)
    submit_evidence_match(tmp_path, "job-1", evidence_result())
    now = datetime.now(timezone.utc).isoformat()
    create_application(tmp_path, Application("app-1", "job-1", "preparing", now, now))
    bad = ResumeSuggestions("job-1", [ResumeSuggestion("wrong-exp", "emphasize", "x", "x", ["ev-1"], ["req-1"])])
    with pytest.raises(ValueError, match="unknown experience_id"):
        submit_resume_suggestions(tmp_path, "job-1", bad)
    good = ResumeSuggestions("job-1", [ResumeSuggestion("exp-1", "emphasize", "Built structured output validation.", "Emphasized structured output validation work.", ["ev-1"], ["req-1"])])
    artifact = submit_resume_suggestions(tmp_path, "job-1", good)
    assert artifact.input_refs["evidence_match_version"] == 1


@pytest.mark.parametrize("status", ["Missing", "Unsupported"])
def test_resume_submit_rejects_missing_and_unsupported_targets(tmp_path, status):
    setup_state(tmp_path, with_candidate=False)
    result = jd_result(); result["requirements"].append({"requirement_id": "req-2", "category": "skill", "description": "Unproven capability", "importance": "low", "evidence_expected": "Evidence"})
    submit_jd_analysis(tmp_path, "job-1", result)
    create_test_candidate(tmp_path)
    match = evidence_result(); match["matches"].append({"requirement_id": "req-2", "status": status, "evidence_ids": [] if status == "Missing" else ["ev-1"], "reason": "Not supported."})
    submit_evidence_match(tmp_path, "job-1", match)
    now = datetime.now(timezone.utc).isoformat()
    create_application(tmp_path, Application("app-1", "job-1", "preparing", now, now))
    bad = ResumeSuggestions("job-1", [ResumeSuggestion("exp-1", "emphasize", "x", "x", ["ev-1"], ["req-2"])])
    with pytest.raises(ValueError, match="Missing or Unsupported"):
        submit_resume_suggestions(tmp_path, "job-1", bad)
