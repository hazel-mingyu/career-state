from harness.runner import get_next_task
from schemas.job import Job
from tools.create_candidate import create_candidate
from tools.create_job import create_job
from tools.load_state import load_state
from tools.submit_analyze_job_bundle import submit_analyze_job_bundle
from views.job_decision import format_job_decision


def test_bundle_saves_three_versioned_artifacts_with_one_semantic_task(tmp_path):
    create_candidate(tmp_path, {"profile": {"target_role": "AI Product Manager", "education": [{"degree": "Master"}]}, "experiences": [{"experience_id": "e", "text": "x"}], "evidence": [{"evidence_id": "v", "experience_id": "e", "type": "x", "statement": "x", "skills": [], "source": "resume"}]})
    create_job(tmp_path, Job("j", 1, "Co", "AI Product Manager", "JD", "now"))
    task = get_next_task(load_state(tmp_path), "j")
    assert task["action"] == "RUN_ANALYZE_JOB_BUNDLE" and task["semantic_calls_required"] == 1
    artifacts = submit_analyze_job_bundle(tmp_path, "j", {"jd_analysis": {"job_id": "j", "role_summary": "AI Product Manager", "requirements": [
        {"requirement_id": "r1", "category": "capability", "description": "Product delivery", "importance": "high", "evidence_expected": "proof", "is_hard_requirement": False},
        {"requirement_id": "r2", "category": "credential", "description": "Bachelor degree", "importance": "high", "evidence_expected": "degree", "is_hard_requirement": True},
    ]}, "evidence_match": {"job_id": "j", "matches": [
        {"requirement_id": "r1", "status": "Strong", "evidence_ids": ["v"], "reason": "proof"},
        {"requirement_id": "r2", "status": "Strong", "evidence_ids": [], "reason": "profile", "basis": "candidate_profile"},
    ]}})
    assert [item.artifact_type for item in artifacts] == ["jd_analysis", "evidence_match", "fit_decision"]
    fit = artifacts[2].content
    assert fit["match_score"] == 95 and fit["apply_score"] == 95 and fit["recommendation"] == "apply"
    state = load_state(tmp_path)
    assert get_next_task(state, "j")["action"] == "WAIT_FOR_APPLICATION_DECISION"
    output = format_job_decision(state, "j")
    assert "简历匹配度：95 分" in output and "明确投递建议：建议优先投递" in output


def test_bundle_without_target_role_renormalizes_apply_score_and_reuses_artifacts(tmp_path):
    create_candidate(tmp_path, {"profile": {}, "experiences": [{"experience_id": "e", "text": "x"}], "evidence": [{"evidence_id": "v", "experience_id": "e", "type": "x", "statement": "x", "skills": [], "source": "resume"}]})
    create_job(tmp_path, Job("unknown", 1, "Co", "AI PM", "JD", "now"))
    task = get_next_task(load_state(tmp_path), "unknown")
    assert task["action"] == "RUN_ANALYZE_JOB_BUNDLE" and task["semantic_calls_required"] == 1
    artifacts = submit_analyze_job_bundle(tmp_path, "unknown", {"jd_analysis": {"job_id": "unknown", "role_summary": "AI PM", "requirements": [{"requirement_id": "r", "category": "capability", "description": "Delivery", "importance": "high", "evidence_expected": "proof"}]}, "evidence_match": {"job_id": "unknown", "matches": [{"requirement_id": "r", "status": "Strong", "evidence_ids": ["v"], "reason": "proof"}]}})
    state = load_state(tmp_path)
    assert artifacts[2].content["match_score"] == 90
    assert artifacts[2].content["apply_score"] == 90
    assert artifacts[2].content["direction_fit"] == "unknown"
    reused = get_next_task(state, "unknown")
    assert reused["action"] == "WAIT_FOR_APPLICATION_DECISION" and "semantic_calls_required" not in reused
    assert "未设置明确目标方向" in format_job_decision(state, "unknown")
