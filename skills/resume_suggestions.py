from schemas.resume_suggestions import ResumeSuggestion, ResumeSuggestions


def run_mock(candidate: dict, jd_analysis: dict, evidence_match: dict) -> ResumeSuggestions:
    matches = evidence_match.get("matches", [])
    grounded = next((match for match in matches if match["evidence_ids"]), None)
    if not grounded:
        return ResumeSuggestions(job_id=jd_analysis["job_id"], suggestions=[])
    evidence = next(item for item in candidate["evidence"] if item["evidence_id"] == grounded["evidence_ids"][0])
    return ResumeSuggestions(job_id=jd_analysis["job_id"], suggestions=[ResumeSuggestion(evidence["experience_id"], "emphasize", evidence["statement"], evidence["statement"], [evidence["evidence_id"]], [grounded["requirement_id"]])])
