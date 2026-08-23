from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
from harness.router import RUN_EVIDENCE_MATCH, _current_jd, route, select_job
from schemas.artifact import Artifact
from schemas.evidence_match import EvidenceMatch
from skills.evidence_grounding import validate
from tools.load_state import load_state
from tools.save_artifact import save_artifact


def submit_evidence_match(state_dir: str | Path, job_id: str, result: EvidenceMatch | dict) -> Artifact:
    state = load_state(state_dir)
    if route(state, job_id) != RUN_EVIDENCE_MATCH:
        raise ValueError("Evidence Match is not the current Harness action")
    job, candidate = select_job(state, job_id), state["candidate"]
    jd = _current_jd(state["artifacts"], job)
    try:
        match = result if isinstance(result, EvidenceMatch) else EvidenceMatch.from_dict(result)
        validate(match, candidate, jd["content"])
    except ValueError as error:
        raise ValueError(f"Evidence Match submission failed: {error}") from error
    version = max((item["version"] for item in state["artifacts"] if item["artifact_type"] == "evidence_match" and item["job_id"] == job_id), default=0) + 1
    artifact = Artifact(str(uuid4()), "evidence_match", job_id, None, version, datetime.now(timezone.utc).isoformat(), {"candidate_version": candidate["version"], "job_version": job["version"], "jd_analysis_version": jd["version"]}, match.to_dict())
    return save_artifact(state_dir, artifact)
