from skills.fit_scoring import compute_fit_decision

def _data():
    jd = {"job_id":"j", "requirements":[{"requirement_id":"r","importance":"high","is_hard_requirement":False}]}
    match = {"matches":[{"requirement_id":"r","status":"Strong","evidence_ids":["e"],"basis":"evidence"}]}
    return jd, match

def test_alignment_is_semantic_input_and_gap_is_independent():
    jd, match = _data(); candidate = {"profile":{"target_role":"AI PM"}}
    fit = compute_fit_decision(jd, match, candidate, {"alignment":"aligned","rationale":"Agent product ownership", "evidence_requirement_ids":["r"]})
    assert fit.direction_alignment == "aligned" and fit.apply_score == 91
    mismatch = compute_fit_decision(jd, match, candidate, {"alignment":"mismatched","rationale":"Model training work", "evidence_requirement_ids":["r"]})
    assert mismatch.direction_alignment == "mismatched" and mismatch.apply_score == 81

def test_alignment_is_unknown_without_target_role():
    jd, match = _data()
    fit = compute_fit_decision(jd, match, {"profile": {}}, {"alignment":"aligned","rationale":"ignored", "evidence_requirement_ids":["r"]})
    assert fit.direction_alignment == "unknown" and fit.apply_score == 90


def test_direction_fit_is_scoring_availability_not_alignment_outcome():
    jd, match = _data()
    fit = compute_fit_decision(jd, match, {"profile": {"target_role": "AI PM"}}, {"alignment": "mismatched", "rationale": "Different role direction", "evidence_requirement_ids": ["r"]})
    assert fit.direction_fit == "known" and fit.direction_alignment == "mismatched"
