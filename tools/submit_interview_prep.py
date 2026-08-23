from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4, uuid5, NAMESPACE_URL
from harness.router import RUN_INTERVIEW_PREP, _current_jd, _valid_evidence, _valid_resume, route, select_job
from schemas.artifact import Artifact
from schemas.interview_prep import InterviewPrep
from skills.interview_prep_traceability import validate
from tools.load_state import load_state
from tools.save_artifact import save_artifact
def submit_interview_prep(state_dir: str | Path, job_id: str, result: dict):
    state=load_state(state_dir)
    if route(state, job_id) != RUN_INTERVIEW_PREP: raise ValueError("Interview Prep is not the current Harness action")
    job=select_job(state,job_id); candidate=state["candidate"]; app=next(x for x in state["applications"] if x["job_id"]==job_id)
    prep=InterviewPrep.from_dict(result)
    if prep.job_id != job_id or prep.application_id != app["application_id"]: raise ValueError("Interview Prep job/application mismatch")
    jd=_current_jd(state["artifacts"],job); evidence=next(x for x in state["artifacts"] if _valid_evidence(x,candidate,job,state["artifacts"])); resume=next(x for x in state["artifacts"] if _valid_resume(x,candidate,job,app,state["artifacts"]))
    try:
        validate(prep, candidate, jd["content"], evidence["content"], resume["content"])
    except ValueError as error:
        raise ValueError(f"Interview Prep submission failed: {error}") from error
    version=max((x["version"] for x in state["artifacts"] if x["artifact_type"]=="interview_prep" and x["job_id"]==job_id),default=0)+1
    for index, question in enumerate(prep.resume_questions):
        question["prep_question_id"] = str(uuid5(NAMESPACE_URL, f"{job_id}:{app['application_id']}:{version}:{index}"))
    artifact=Artifact(str(uuid4()),"interview_prep",job_id,app["application_id"],version,datetime.now(timezone.utc).isoformat(),{"candidate_version":candidate["version"],"job_version":job["version"],"jd_analysis_version":jd["version"],"evidence_match_version":evidence["version"],"resume_suggestions_version":resume["version"]},prep.to_dict())
    return save_artifact(state_dir,artifact)
