from typing import Any

WAIT_FOR_JOB = "WAIT_FOR_JOB"
WAIT_FOR_JOB_SELECTION = "WAIT_FOR_JOB_SELECTION"
WAIT_FOR_CANDIDATE_PROFILE = "WAIT_FOR_CANDIDATE_PROFILE"
RUN_JD_ANALYSIS = "RUN_JD_ANALYSIS"
RUN_ANALYZE_JOB_BUNDLE = "RUN_ANALYZE_JOB_BUNDLE"
RUN_EVIDENCE_MATCH = "RUN_EVIDENCE_MATCH"
WAIT_FOR_APPLICATION_DECISION = "WAIT_FOR_APPLICATION_DECISION"
RUN_RESUME_SUGGESTIONS = "RUN_RESUME_SUGGESTIONS"
RUN_INTERVIEW_PREP = "RUN_INTERVIEW_PREP"
WAIT_FOR_APPLICATION_CONFIRMATION = "WAIT_FOR_APPLICATION_CONFIRMATION"
NO_ACTION = "NO_ACTION"


def _base(artifact: dict[str, Any], artifact_type: str, job: dict) -> bool:
    return artifact["artifact_type"] == artifact_type and artifact["job_id"] == job["job_id"]


def select_job(state: dict[str, Any], job_id: str | None = None) -> dict[str, Any] | None:
    """Return the explicitly selected Job, or None when user selection is required."""
    jobs = state.get("jobs", [])
    if job_id is not None:
        job = next((item for item in jobs if item["job_id"] == job_id), None)
        if job is None:
            raise ValueError(f"Job not found: {job_id}")
        return job
    if len(jobs) == 1:
        return next(iter(jobs))
    return None


def _valid_jd(artifact: dict[str, Any], job: dict) -> bool:
    return _base(artifact, "jd_analysis", job) and artifact.get("input_refs") == {"job_version": job["version"]}


def _current_jd(artifacts: list[dict[str, Any]], job: dict) -> dict[str, Any] | None:
    valid = [item for item in artifacts if _valid_jd(item, job)]
    return max(valid, key=lambda item: item["version"], default=None)


def _valid_evidence(artifact: dict[str, Any], candidate: dict, job: dict, artifacts: list[dict[str, Any]]) -> bool:
    refs = artifact.get("input_refs", {})
    current_jd = _current_jd(artifacts, job)
    return (_base(artifact, "evidence_match", job) and refs.get("candidate_version") == candidate["version"] and refs.get("job_version") == job["version"] and current_jd is not None and refs.get("jd_analysis_version") == current_jd["version"])


def _valid_resume(artifact: dict[str, Any], candidate: dict, job: dict, application: dict, artifacts: list[dict[str, Any]]) -> bool:
    refs = artifact.get("input_refs", {})
    current_jd = _current_jd(artifacts, job)
    return (_base(artifact, "resume_suggestions", job) and artifact.get("application_id") == application["application_id"] and refs.get("candidate_version") == candidate["version"] and refs.get("job_version") == job["version"] and current_jd is not None and refs.get("jd_analysis_version") == current_jd["version"] and any(_valid_evidence(item, candidate, job, artifacts) and item["version"] == refs.get("evidence_match_version") and item["input_refs"].get("jd_analysis_version") == refs.get("jd_analysis_version") for item in artifacts))

def _valid_interview_prep(artifact, candidate, job, application, artifacts):
    refs = artifact.get("input_refs", {})
    return _base(artifact, "interview_prep", job) and artifact.get("application_id") == application["application_id"] and refs.get("candidate_version") == candidate["version"] and refs.get("job_version") == job["version"] and any(_valid_resume(item, candidate, job, application, artifacts) and item["version"] == refs.get("resume_suggestions_version") for item in artifacts)


def route(state: dict[str, Any], job_id: str | None = None) -> str:
    candidate, jobs = state.get("candidate"), state.get("jobs", [])
    if not jobs:
        return WAIT_FOR_JOB
    job = select_job(state, job_id)
    if job is None:
        return WAIT_FOR_JOB_SELECTION
    artifacts = state.get("artifacts", [])
    if not any(_valid_jd(item, job) for item in artifacts):
        return RUN_ANALYZE_JOB_BUNDLE if candidate else RUN_JD_ANALYSIS
    if not candidate:
        return WAIT_FOR_CANDIDATE_PROFILE
    if not any(_valid_evidence(item, candidate, job, artifacts) for item in artifacts):
        return RUN_EVIDENCE_MATCH
    applications = [item for item in state.get("applications", []) if item["job_id"] == job["job_id"]]
    if not applications:
        return WAIT_FOR_APPLICATION_DECISION
    application = applications[0]
    if application["status"] == "preparing":
        return WAIT_FOR_APPLICATION_CONFIRMATION if any(_valid_resume(item, candidate, job, application, artifacts) for item in artifacts) else RUN_RESUME_SUGGESTIONS
    if application["status"] == "applied": return NO_ACTION
    if application["status"] == "interviewing":
        return NO_ACTION if any(_valid_interview_prep(item, candidate, job, application, artifacts) for item in artifacts) else RUN_INTERVIEW_PREP
    return NO_ACTION
