from schemas.resume_suggestions import ResumeSuggestions


def validate(result: ResumeSuggestions, candidate: dict, jd_analysis: dict, evidence_match: dict) -> None:
    """Check deterministic references only; it does not judge natural-language truthfulness."""
    if result.job_id != jd_analysis["job_id"] or result.job_id != evidence_match["job_id"]:
        raise ValueError("Resume traceability failed: job_id is inconsistent")
    experiences = {item["experience_id"] for item in candidate.get("experiences", [])}
    evidence_by_id = {item["evidence_id"]: item for item in candidate.get("evidence", [])}
    requirements = {item["requirement_id"] for item in jd_analysis.get("requirements", [])}
    match_status = {item["requirement_id"]: item["status"] for item in evidence_match.get("matches", [])}
    for suggestion in result.suggestions:
        if suggestion.experience_id not in experiences:
            raise ValueError("Resume traceability failed: unknown experience_id")
        if not suggestion.supporting_evidence_ids:
            raise ValueError("Resume traceability failed: supporting evidence is required")
        if not suggestion.target_requirement_ids:
            raise ValueError("Resume traceability failed: target requirement is required")
        if unknown := set(suggestion.supporting_evidence_ids) - set(evidence_by_id):
            raise ValueError(f"Resume traceability failed: unknown evidence IDs: {sorted(unknown)}")
        if unknown := set(suggestion.target_requirement_ids) - requirements:
            raise ValueError(f"Resume traceability failed: unknown requirement IDs: {sorted(unknown)}")
        if any(evidence_by_id[item_id]["experience_id"] != suggestion.experience_id for item_id in suggestion.supporting_evidence_ids):
            raise ValueError("Resume traceability failed: evidence belongs to another experience")
        prohibited = [item_id for item_id in suggestion.target_requirement_ids if match_status.get(item_id) in {"Missing", "Unsupported"}]
        if prohibited:
            raise ValueError(f"Resume traceability failed: Missing or Unsupported requirements cannot be targeted: {prohibited}")
