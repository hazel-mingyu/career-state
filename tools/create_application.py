import json
from datetime import datetime, timezone
from pathlib import Path
from schemas.application import Application
from tools.load_state import ensure_state_dirs, load_state, state_paths


def create_application(state_dir: str | Path, application: Application, state: dict | None = None) -> Application:
    ensure_state_dirs(state_dir)
    state = load_state(state_dir) if state is None else state
    if not any(job["job_id"] == application.job_id for job in state["jobs"]):
        raise ValueError(f"Application job not found: {application.job_id}")
    if application.status != "preparing":
        raise ValueError("New Application must start in preparing status")
    path = state_paths(state_dir)["applications"] / f"{application.application_id}.json"
    if path.exists():
        raise ValueError(f"Application already exists: {application.application_id}")
    path.write_text(json.dumps(application.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    return application
