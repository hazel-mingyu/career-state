from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
from harness.router import RUN_JD_ANALYSIS, route, select_job
from schemas.artifact import Artifact
from schemas.jd_analysis import JDAnalysis
from tools.load_state import load_state
from tools.save_artifact import save_artifact


def submit_jd_analysis(state_dir: str | Path, job_id: str, result: JDAnalysis | dict) -> Artifact:
    state = load_state(state_dir)
    if route(state, job_id) != RUN_JD_ANALYSIS:
        raise ValueError("JD Analysis is not the current Harness action")
    job = select_job(state, job_id)
    try:
        analysis = result if isinstance(result, JDAnalysis) else JDAnalysis.from_dict(result)
        if analysis.job_id != job_id:
            raise ValueError("job_id does not match selected Job")
    except ValueError as error:
        raise ValueError(f"JD Analysis submission failed: {error}") from error
    version = max((item["version"] for item in state["artifacts"] if item["artifact_type"] == "jd_analysis" and item["job_id"] == job_id), default=0) + 1
    artifact = Artifact(str(uuid4()), "jd_analysis", job_id, None, version, datetime.now(timezone.utc).isoformat(), {"job_version": job["version"]}, analysis.to_dict())
    return save_artifact(state_dir, artifact)
