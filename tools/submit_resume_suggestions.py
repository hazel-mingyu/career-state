from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
from harness.router import RUN_RESUME_SUGGESTIONS, _current_jd, _valid_evidence, route, select_job
from schemas.artifact import Artifact
from schemas.resume_suggestions import ResumeSuggestions
from skills.resume_traceability import validate
from tools.load_state import load_state
from tools.save_artifact import save_artifact


def submit_resume_suggestions(state_dir: str | Path, job_id: str, result: ResumeSuggestions | dict) -> Artifact:
    state = load_state(state_dir)
    if route(state, job_id) != RUN_RESUME_SUGGESTIONS:
        raise ValueError("Resume Suggestions is not the current Harness action")
    job, candidate = select_job(state, job_id), state["candidate"]
    jd = _current_jd(state["artifacts"], job)
    evidence = next(item for item in state["artifacts"] if _valid_evidence(item, candidate, job, state["artifacts"]))
    application = next(item for item in state["applications"] if item["job_id"] == job_id)
    try:
        suggestions = result if isinstance(result, ResumeSuggestions) else ResumeSuggestions.from_dict(result)
        validate(suggestions, candidate, jd["content"], evidence["content"])
    except ValueError as error:
        raise ValueError(f"Resume Suggestions submission failed: {error}") from error
    version = max((item["version"] for item in state["artifacts"] if item["artifact_type"] == "resume_suggestions" and item["job_id"] == job_id), default=0) + 1
    artifact = Artifact(str(uuid4()), "resume_suggestions", job_id, application["application_id"], version, datetime.now(timezone.utc).isoformat(), {"candidate_version": candidate["version"], "job_version": job["version"], "jd_analysis_version": jd["version"], "evidence_match_version": evidence["version"]}, suggestions.to_dict())
    return save_artifact(state_dir, artifact)
