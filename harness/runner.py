"""Prepare deterministic Harness actions for Codex; this module never calls a model."""
from harness.router import RUN_ANALYZE_JOB_BUNDLE, RUN_EVIDENCE_MATCH, RUN_INTERVIEW_PREP, RUN_JD_ANALYSIS, RUN_RESUME_SUGGESTIONS, _current_jd, _valid_evidence, _valid_resume, route, select_job
from skills.interview_prep_traceability import usable_evidence_ids


def get_next_task(state: dict, job_id: str | None = None) -> dict:
    """Return the Router action and only the state inputs required for that action."""
    action = route(state, job_id)
    task = {"action": action, "job_id": job_id}
    if action not in {RUN_JD_ANALYSIS, RUN_ANALYZE_JOB_BUNDLE, RUN_EVIDENCE_MATCH, RUN_RESUME_SUGGESTIONS, RUN_INTERVIEW_PREP}:
        return task
    job = select_job(state, job_id)
    task["job_id"] = job["job_id"]
    if action == RUN_JD_ANALYSIS:
        task["input"] = {key: job[key] for key in ("job_id", "company", "title", "jd_text")}
        return task
    if action == RUN_ANALYZE_JOB_BUNDLE:
        task["semantic_calls_required"] = 1
        task["input"] = {"job": {key: job[key] for key in ("job_id", "company", "title", "jd_text")}, "candidate": state["candidate"]}
        return task
    candidate = state["candidate"]
    jd = _current_jd(state["artifacts"], job)
    if action == RUN_EVIDENCE_MATCH:
        task["input"] = {"candidate": candidate, "jd_analysis": jd["content"]}
        return task
    evidence = next(item for item in state["artifacts"] if _valid_evidence(item, candidate, job, state["artifacts"]))
    if action == RUN_INTERVIEW_PREP:
        application = next(item for item in state["applications"] if item["job_id"] == job["job_id"])
        resume = next(item for item in state["artifacts"] if _valid_resume(item, candidate, job, application, state["artifacts"]))
        usable_ids = usable_evidence_ids(evidence["content"], resume["content"])
        task["semantic_calls_required"] = 1
        task["input"] = {"job": {key: job[key] for key in ("job_id", "company", "title")}, "candidate_evidence": [item for item in candidate["evidence"] if item["evidence_id"] in usable_ids], "jd_analysis": jd["content"], "evidence_match": evidence["content"], "resume_suggestions": resume["content"]}
        return task
    task["input"] = {"candidate": candidate, "jd_analysis": jd["content"], "evidence_match": evidence["content"]}
    return task


def run_next(state_dir: str, state: dict, job_id: str | None = None) -> str:
    """Compatibility helper that reports the next action without semantic execution."""
    return get_next_task(state, job_id)["action"]
