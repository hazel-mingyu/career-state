"""Persist one semantic Job analysis as three independently versioned Artifacts."""
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from harness.router import RUN_ANALYZE_JOB_BUNDLE, route, select_job
from schemas.artifact import Artifact
from schemas.evidence_match import EvidenceMatch
from schemas.jd_analysis import JDAnalysis
from skills.evidence_grounding import validate as validate_grounding
from skills.fit_scoring import compute_fit_decision
from tools.load_state import load_state
from tools.save_artifact import save_artifact


def submit_analyze_job_bundle(state_dir: str | Path, job_id: str, result: dict) -> tuple[Artifact, Artifact, Artifact]:
    state = load_state(state_dir)
    if route(state, job_id) != RUN_ANALYZE_JOB_BUNDLE:
        raise ValueError("Analyze Job Bundle is not the current Harness action")
    if set(result) not in ({"jd_analysis", "evidence_match"}, {"jd_analysis", "evidence_match", "direction_alignment"}):
        raise ValueError("Analyze Job Bundle must contain JD, evidence, and optional direction alignment")
    job, candidate = select_job(state, job_id), state["candidate"]
    try:
        jd = JDAnalysis.from_dict(result["jd_analysis"])
        evidence = EvidenceMatch.from_dict(result["evidence_match"])
        if jd.job_id != job_id or evidence.job_id != job_id:
            raise ValueError("job_id does not match selected Job")
        validate_grounding(evidence, candidate, jd.to_dict())
        alignment = result.get("direction_alignment")
        if alignment and alignment.get("alignment") != "unknown":
            valid_ids = {item.requirement_id for item in jd.requirements}
            if not alignment.get("rationale") or not set(alignment.get("evidence_requirement_ids", [])) <= valid_ids: raise ValueError("Direction alignment has invalid JD evidence")
        fit = compute_fit_decision(jd.to_dict(), evidence.to_dict(), candidate, alignment)
    except ValueError as error:
        raise ValueError(f"Analyze Job Bundle submission failed: {error}") from error
    now = datetime.now(timezone.utc).isoformat()
    jd_version = max((item["version"] for item in state["artifacts"] if item["artifact_type"] == "jd_analysis" and item["job_id"] == job_id), default=0) + 1
    evidence_version = max((item["version"] for item in state["artifacts"] if item["artifact_type"] == "evidence_match" and item["job_id"] == job_id), default=0) + 1
    fit_version = max((item["version"] for item in state["artifacts"] if item["artifact_type"] == "fit_decision" and item["job_id"] == job_id), default=0) + 1
    jd_artifact = Artifact(str(uuid4()), "jd_analysis", job_id, None, jd_version, now, {"job_version": job["version"]}, jd.to_dict())
    evidence_artifact = Artifact(str(uuid4()), "evidence_match", job_id, None, evidence_version, now, {"candidate_version": candidate["version"], "job_version": job["version"], "jd_analysis_version": jd_version}, evidence.to_dict())
    fit_artifact = Artifact(str(uuid4()), "fit_decision", job_id, None, fit_version, now, {"candidate_version": candidate["version"], "job_version": job["version"], "jd_analysis_version": jd_version, "evidence_match_version": evidence_version}, fit.to_dict())
    for artifact in (jd_artifact, evidence_artifact, fit_artifact):
        save_artifact(state_dir, artifact)
    return jd_artifact, evidence_artifact, fit_artifact
