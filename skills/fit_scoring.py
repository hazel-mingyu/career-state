"""Reproducible scoring for a validated JD Analysis and Evidence Match."""
from schemas.fit_decision import FitDecision, ScoreExplanation

_IMPORTANCE = {"high": 5, "medium": 3, "low": 1}


def _evidence_strength(match: dict) -> float:
    if match["basis"] == "candidate_profile":
        return 1.0
    if match["status"] == "Strong":
        return 1.0 if len(match["evidence_ids"]) >= 2 else 0.9
    if match["status"] == "Partial":
        return 0.65 if len(match["evidence_ids"]) >= 2 else 0.55
    return 0.0


def compute_fit_decision(jd_analysis: dict, evidence_match: dict, candidate: dict, direction_alignment: dict | None = None) -> FitDecision:
    matches = {item["requirement_id"]: item for item in evidence_match["matches"]}
    explanation, total, earned = [], 0, 0.0
    high_total, high_earned, hard_missing, hard_partial = 0, 0.0, 0, 0
    for requirement in jd_analysis["requirements"]:
        match = matches[requirement["requirement_id"]]
        weight = _IMPORTANCE[requirement["importance"]]
        strength = _evidence_strength(match)
        contribution = weight * strength
        total += weight; earned += contribution
        if requirement["importance"] == "high":
            high_total += weight; high_earned += contribution
        if requirement["is_hard_requirement"]:
            hard_missing += match["status"] in {"Missing", "Unsupported"}
            hard_partial += match["status"] == "Partial"
        explanation.append(ScoreExplanation(requirement["requirement_id"], weight, requirement["is_hard_requirement"], match["status"], strength, contribution))
    match_score = round(100 * earned / total) if total else 0
    core_readiness = 100 * high_earned / high_total if high_total else match_score
    target = str(candidate.get("profile", {}).get("target_role", "")).replace(" ", "").lower()
    title = jd_analysis.get("role_summary", "").replace(" ", "").lower()
    direction_alignment = direction_alignment or {"alignment": "unknown", "rationale": "", "evidence_requirement_ids": []}
    alignment = direction_alignment["alignment"] if target else "unknown"
    direction_known = alignment != "unknown"
    direction = {"aligned": 100, "partial": 50, "mismatched": 0, "unknown": 0}[alignment]
    base = (0.7 * match_score + 0.2 * core_readiness + 0.1 * direction) if direction_known else (0.7 * match_score + 0.2 * core_readiness) / 0.9
    apply_score = max(0, round(base - 25 * hard_missing - 8 * hard_partial))
    level = "high" if match_score >= 75 else "medium" if match_score >= 50 else "low"
    recommendation = "apply" if apply_score >= 70 and not hard_missing else "consider" if apply_score >= 45 else "not_priority"
    return FitDecision(jd_analysis["job_id"], match_score, apply_score, level, recommendation, "known" if direction_known else "unknown", explanation, alignment, direction_alignment["rationale"], direction_alignment["evidence_requirement_ids"])
