from views.job_comparison import build_job_comparison_view, format_job_comparison


def _state():
    jobs = [{"job_id": value, "version": 1, "company": value.upper(), "title": "PM"} for value in ("a", "b", "c")]
    artifacts = []
    for value, apply, match in (("a", 90, 80), ("b", 75, 90), ("c", 90, 80)):
        artifacts.extend([
            {"artifact_type": "jd_analysis", "job_id": value, "version": 1, "input_refs": {"job_version": 1}, "content": {"requirements": [{"requirement_id": "r", "description": "Delivery"}]}},
            {"artifact_type": "evidence_match", "job_id": value, "version": 1, "input_refs": {"candidate_version": 1, "job_version": 1, "jd_analysis_version": 1}, "content": {"matches": [{"requirement_id": "r", "status": "Strong"}]}},
            {"artifact_type": "fit_decision", "job_id": value, "version": 1, "input_refs": {"candidate_version": 1, "job_version": 1, "jd_analysis_version": 1, "evidence_match_version": 1}, "content": {"match_score": match, "apply_score": apply, "recommendation": "apply"}},
        ])
    return {"candidate": {"version": 1}, "jobs": jobs, "applications": [], "artifacts": artifacts}


def test_comparison_reuses_valid_decisions_and_has_stable_tie_break():
    state = _state()
    first, second = build_job_comparison_view(state), build_job_comparison_view(state)
    assert first == second
    assert first["ranking"] == ["a", "c", "b"]  # apply, match, then job_id
    assert "岗位横向比较" in format_job_comparison(first)
