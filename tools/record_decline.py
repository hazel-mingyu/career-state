import json
from datetime import datetime, timezone
from uuid import uuid4
from pathlib import Path
from schemas.decline import Decline
from tools.load_state import ensure_state_dirs, load_state, state_paths
from tools.update_application_status import update_application_status

def record_decline(state_dir: str | Path, job_id: str, reason_type="low_priority", topic="current_job", detail="", source="derived_from_job_analysis") -> Decline:
    state = load_state(state_dir)
    if not any(job["job_id"] == job_id for job in state["jobs"]): raise ValueError("Job not found")
    app = next((item for item in state["applications"] if item["job_id"] == job_id), None)
    if app and app["status"] in {"applied", "interviewing"}: raise ValueError("Cannot record pre-application decline after external submission")
    existing = next((item for item in state["declines"] if item["job_id"] == job_id and item["reason_type"] == reason_type and item["topic"] == topic and item["detail"] == detail and item["source"] == source), None)
    if existing: return Decline(**existing)
    decline = Decline(job_id, reason_type, topic, detail, source, datetime.now(timezone.utc).isoformat(), str(uuid4()))
    ensure_state_dirs(state_dir)
    path = state_paths(state_dir)["declines"] / f"{decline.decline_id}.json"
    path.write_text(json.dumps(decline.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    if app and app["status"] == "preparing":
        update_application_status(state_dir, app["application_id"], "closed")
    return decline
