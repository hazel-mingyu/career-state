import json
from datetime import datetime, timezone
from pathlib import Path
from schemas.job import Job
from tools.load_state import ensure_state_dirs, state_paths


def create_job(state_dir: str | Path, job: Job) -> Job:
    ensure_state_dirs(state_dir)
    path = state_paths(state_dir)["jobs"] / f"{job.job_id}.json"
    if path.exists():
        raise ValueError(f"Job already exists: {job.job_id}")
    if not job.created_at:
        job.created_at = datetime.now(timezone.utc).isoformat()
    path.write_text(json.dumps(job.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    return job
