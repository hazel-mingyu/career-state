from schemas.evidence_match import EvidenceMatch, Match


def run_mock(candidate: dict, jd_analysis: dict) -> EvidenceMatch:
    """Offline-only fixed result used by the V0 demo."""
    evidence_ids = [item["evidence_id"] for item in candidate.get("evidence", [])]
    requirement = jd_analysis["requirements"][0]
    return EvidenceMatch(job_id=jd_analysis["job_id"], matches=[Match(requirement["requirement_id"], "Partial" if evidence_ids else "Missing", evidence_ids[:1], "Mock result grounded only in candidate evidence." if evidence_ids else "No candidate evidence available.")])
