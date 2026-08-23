"""Create/reuse a preparing Application after an explicit user decision."""
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from harness.runner import get_next_task
from schemas.application import Application
from tools.create_application import create_application
from tools.load_state import load_state


def start_application_preparation(state_dir: str | Path, job_id: str) -> dict:
    state = load_state(state_dir)
    if not any(job["job_id"] == job_id for job in state["jobs"]):
        raise ValueError(f"Job not found: {job_id}")
    existing = next((item for item in state["applications"] if item["job_id"] == job_id), None)
    if existing is None:
        now = datetime.now(timezone.utc).isoformat()
        create_application(state_dir, Application(str(uuid4()), job_id, "preparing", now, now), state)
        refreshed = load_state(state_dir)
    else:
        refreshed = state
    return {"application": next(item for item in refreshed["applications"] if item["job_id"] == job_id), "next_task": get_next_task(refreshed, job_id)}
