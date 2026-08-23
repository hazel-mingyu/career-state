from views.decline_patterns import build_decline_pattern_view

def _state(alignments):
    declines = [{"job_id": f"j{i}", "reason_type": "capability_gap", "topic": "sql", "source": "derived_from_job_analysis"} for i in range(len(alignments))]
    artifacts = [{"artifact_type": "fit_decision", "job_id": f"j{i}", "content": {"direction_alignment": alignment, "recommendation": recommendation}} for i, (alignment, recommendation) in enumerate(alignments)]
    return {"declines": declines, "artifacts": artifacts}

def test_aligned_worthwhile_jobs_gate_capability_building():
    pattern = build_decline_pattern_view(_state([("aligned", "apply"), ("aligned", "apply"), ("mismatched", "not_priority")]))["patterns"][0]
    assert pattern["recommendation_type"] == "capability_building"

def test_mismatched_or_unknown_jobs_do_not_create_capability_advice():
    mismatch = build_decline_pattern_view(_state([("mismatched", "not_priority")] * 3))["patterns"][0]
    unknown = build_decline_pattern_view(_state([("unknown", "apply"), ("partial", "apply"), ("unknown", "apply")]))["patterns"][0]
    assert mismatch["recommendation_type"] == "search_direction"
    assert unknown["recommendation_type"] == "insufficient_evidence"
