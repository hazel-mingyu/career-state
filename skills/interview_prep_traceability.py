from schemas.interview_prep import InterviewPrep


def usable_evidence_ids(evidence_match: dict, resume_suggestions: dict) -> set[str]:
    """Return current Candidate evidence explicitly used by the job artifacts."""
    matched = {
        evidence_id
        for match in evidence_match.get("matches", [])
        for evidence_id in match.get("evidence_ids", [])
    }
    suggested = {
        evidence_id
        for suggestion in resume_suggestions.get("suggestions", [])
        for evidence_id in suggestion.get("supporting_evidence_ids", [])
    }
    return matched | suggested


def validate(
    prep: InterviewPrep,
    candidate: dict,
    jd_analysis: dict,
    evidence_match: dict,
    resume_suggestions: dict,
) -> None:
    """Validate persisted Interview Prep references without judging their content."""
    requirements = {
        requirement["requirement_id"]
        for requirement in jd_analysis.get("requirements", [])
    }
    candidate_evidence = {
        evidence["evidence_id"] for evidence in candidate.get("evidence", [])
    }
    usable_evidence = usable_evidence_ids(evidence_match, resume_suggestions)

    for risk_area in prep.risk_areas:
        if not isinstance(risk_area, dict):
            raise ValueError("Interview Prep traceability failed: risk area must be an object")
        requirement_id = risk_area.get("requirement_id")
        if requirement_id is not None and requirement_id not in requirements:
            raise ValueError(
                f"Interview Prep traceability failed: unknown risk requirement_id: {requirement_id}"
            )

    for question in prep.resume_questions:
        if not isinstance(question, dict):
            raise ValueError("Interview Prep traceability failed: resume question must be an object")
        requirement_id = question.get("requirement_id")
        if requirement_id is not None and requirement_id not in requirements:
            raise ValueError(
                f"Interview Prep traceability failed: unknown resume question requirement_id: {requirement_id}"
            )
        evidence_id = question.get("evidence_id")
        if evidence_id is not None and evidence_id not in candidate_evidence:
            raise ValueError(
                f"Interview Prep traceability failed: unknown resume question evidence_id: {evidence_id}"
            )
        if evidence_id is not None and evidence_id not in usable_evidence:
            raise ValueError(
                f"Interview Prep traceability failed: unavailable resume question evidence_id: {evidence_id}"
            )
