from datetime import datetime, timezone
import importlib

from eval.test_current_job_brief import _setup_complete_job
from harness.runner import get_next_task
from schemas.application import Application
from schemas.job import Job
from tools.create_application import create_application
from tools.create_candidate import create_candidate
from tools.create_job import create_job
from tools.load_state import load_state
from tools.record_interview_invitation import record_interview_invitation
from tools.submit_analyze_job_bundle import submit_analyze_job_bundle
from tools.submit_interview_prep import submit_interview_prep
from tools.submit_resume_suggestions import submit_resume_suggestions
from tools.update_application_status import update_application_status
import pytest


def _prep_payload(application_id, *, risk_requirement="req-gap", question_requirement="req-strong", evidence_id="ev-1"):
    return {"job_id":"job-brief", "application_id":application_id, "job_focus":["Evaluation"], "risk_areas":[{"requirement_id":risk_requirement,"risk":"Python gap"}], "resume_questions":[{"evidence_id":evidence_id,"requirement_id":question_requirement,"question":"Explain delivery"},{"evidence_id":evidence_id,"requirement_id":question_requirement,"question":"Explain metrics"}], "preparation_items":[{"priority":"P0","text":"Prepare evidence"}]}


def _create_other_job_requirement(tmp_path):
    create_job(tmp_path, Job("job-other", 1, "Other", "Algorithm PM", "Own model training.", "now"))
    submit_analyze_job_bundle(tmp_path, "job-other", {"jd_analysis": {"job_id": "job-other", "role_summary": "Owns model training.", "requirements": [{"requirement_id": "req-other-job", "category": "skill", "description": "Model training", "importance": "high", "evidence_expected": "Training evidence"}]}, "evidence_match": {"job_id": "job-other", "matches": [{"requirement_id": "req-other-job", "status": "Missing", "evidence_ids": [], "reason": "No training evidence."}]}})


def _setup_with_unreferenced_evidence(tmp_path):
    create_candidate(tmp_path, {"profile": {"target_role": "AI PM"}, "experiences": [{"experience_id": "exp-1", "text": "Built evaluation workflows."}], "evidence": [{"evidence_id": "ev-1", "experience_id": "exp-1", "type": "achievement", "statement": "Built evaluation workflows.", "skills": ["evaluation"], "source": "resume"}, {"evidence_id": "ev-2", "experience_id": "exp-1", "type": "achievement", "statement": "Unrelated achievement.", "skills": ["other"], "source": "resume"}]})
    create_job(tmp_path, Job("job-brief", 1, "Example", "AI PM", "Own evaluation workflows.", "now"))
    submit_analyze_job_bundle(tmp_path, "job-brief", {"jd_analysis": {"job_id": "job-brief", "role_summary": "Owns evaluation.", "requirements": [{"requirement_id": "req-strong", "category": "experience", "description": "Evaluation workflow delivery", "importance": "high", "evidence_expected": "Delivery evidence"}, {"requirement_id": "req-gap", "category": "skill", "description": "Python", "importance": "medium", "evidence_expected": "Python evidence"}]}, "evidence_match": {"job_id": "job-brief", "matches": [{"requirement_id": "req-strong", "status": "Strong", "evidence_ids": ["ev-1"], "reason": "Confirmed delivery evidence."}, {"requirement_id": "req-gap", "status": "Missing", "evidence_ids": [], "reason": "No confirmed evidence."}]}})
    now = datetime.now(timezone.utc).isoformat()
    create_application(tmp_path, Application("app-brief", "job-brief", "preparing", now, now))
    submit_resume_suggestions(tmp_path, "job-brief", {"job_id": "job-brief", "suggestions": [{"experience_id": "exp-1", "action": "emphasize", "original_text": "Built evaluation workflows.", "suggested_text": "Emphasize evaluation workflow delivery.", "supporting_evidence_ids": ["ev-1"], "target_requirement_ids": ["req-strong"]}]})
    update_application_status(tmp_path, "app-brief", "applied")

def test_invitation_transitions_once_and_reuses_valid_prep(tmp_path):
    _setup_complete_job(tmp_path, status="applied")
    app = load_state(tmp_path)["applications"][0]
    task = record_interview_invitation(tmp_path, app["application_id"])
    assert task["application"]["status"] == "interviewing" and task["next_task"]["action"] == "RUN_INTERVIEW_PREP"
    artifact = submit_interview_prep(tmp_path, "job-brief", _prep_payload(app["application_id"]))
    ids = [item["prep_question_id"] for item in artifact.content["resume_questions"]]
    assert len(set(ids)) == 2 and ids == [item["prep_question_id"] for item in artifact.content["resume_questions"]]
    again = record_interview_invitation(tmp_path, app["application_id"])
    assert again["next_task"]["action"] == "NO_ACTION"


@pytest.mark.parametrize("field,value", [("risk_requirement", "req-missing"), ("question_requirement", "req-missing")])
def test_interview_prep_rejects_requirement_not_in_current_jd(tmp_path, field, value):
    _setup_complete_job(tmp_path, status="applied")
    app = load_state(tmp_path)["applications"][0]
    record_interview_invitation(tmp_path, app["application_id"])
    values = {field: value}
    with pytest.raises(ValueError, match="unknown .*requirement_id"):
        submit_interview_prep(tmp_path, "job-brief", _prep_payload(app["application_id"], **values))


@pytest.mark.parametrize("field", ["risk_requirement", "question_requirement"])
def test_interview_prep_rejects_other_job_requirement(tmp_path, field):
    _setup_complete_job(tmp_path, status="applied")
    _create_other_job_requirement(tmp_path)
    app = load_state(tmp_path)["applications"][0]
    record_interview_invitation(tmp_path, app["application_id"])
    values = {field: "req-other-job"}
    with pytest.raises(ValueError, match="unknown .*requirement_id"):
        submit_interview_prep(tmp_path, "job-brief", _prep_payload(app["application_id"], **values))


def test_interview_prep_rejects_unknown_evidence(tmp_path):
    _setup_complete_job(tmp_path, status="applied")
    app = load_state(tmp_path)["applications"][0]
    record_interview_invitation(tmp_path, app["application_id"])
    with pytest.raises(ValueError, match="unknown resume question evidence_id"):
        submit_interview_prep(tmp_path, "job-brief", _prep_payload(app["application_id"], evidence_id="ev-missing"))


def test_interview_prep_rejects_current_but_unavailable_evidence(tmp_path):
    _setup_with_unreferenced_evidence(tmp_path)
    app = load_state(tmp_path)["applications"][0]
    record_interview_invitation(tmp_path, app["application_id"])
    task = get_next_task(load_state(tmp_path), "job-brief")
    assert [item["evidence_id"] for item in task["input"]["candidate_evidence"]] == ["ev-1"]
    with pytest.raises(ValueError, match="unavailable resume question evidence_id"):
        submit_interview_prep(tmp_path, "job-brief", _prep_payload(app["application_id"], evidence_id="ev-2"))


def test_existing_interview_invitation_reuses_loaded_state(tmp_path, monkeypatch):
    _setup_complete_job(tmp_path, status="applied")
    app = load_state(tmp_path)["applications"][0]
    record_interview_invitation(tmp_path, app["application_id"])
    module = importlib.import_module("tools.record_interview_invitation")
    original_load = module.load_state
    calls = 0

    def counted_load(state_dir):
        nonlocal calls
        calls += 1
        return original_load(state_dir)

    monkeypatch.setattr(module, "load_state", counted_load)
    result = module.record_interview_invitation(tmp_path, app["application_id"])
    assert result["application"]["status"] == "interviewing" and calls == 1
