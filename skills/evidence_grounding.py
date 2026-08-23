from schemas.evidence_match import EvidenceMatch


def validate(result: EvidenceMatch, candidate: dict, jd_analysis: dict) -> None:
    """Deterministically enforce references and coverage after schema validation."""
    if result.job_id != jd_analysis["job_id"]:
        raise ValueError("Evidence grounding failed: job_id does not match JD Analysis")
    expected = [item["requirement_id"] for item in jd_analysis["requirements"]]
    actual = [item.requirement_id for item in result.matches]
    if len(actual) != len(set(actual)) or set(actual) != set(expected):
        raise ValueError("Evidence grounding failed: matches must cover each requirement exactly once")
    known_evidence = {item["evidence_id"] for item in candidate.get("evidence", [])}
    categories = {item["requirement_id"]: item["category"] for item in jd_analysis["requirements"]}
    for match in result.matches:
        unknown = set(match.evidence_ids) - known_evidence
        if unknown:
            raise ValueError(f"Evidence grounding failed: unknown evidence IDs: {sorted(unknown)}")
        if match.basis == "candidate_profile":
            if categories[match.requirement_id] not in {"credential", "availability"}:
                raise ValueError("Evidence grounding failed: candidate_profile basis is only allowed for credential or availability")
            if match.evidence_ids:
                raise ValueError("Evidence grounding failed: candidate_profile basis must not cite evidence")
            continue
        if match.status == "Missing" and match.evidence_ids:
            raise ValueError("Evidence grounding failed: Missing must not cite evidence")
        if match.status != "Missing" and not match.evidence_ids:
            raise ValueError(f"Evidence grounding failed: {match.status} must cite evidence")
