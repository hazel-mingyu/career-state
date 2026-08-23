import json
from datetime import datetime, timezone
from pathlib import Path
from schemas.application import Application
from tools.load_state import state_paths

ALLOWED_TRANSITIONS = {"preparing": {"applied", "closed"}, "applied": {"interviewing"}, "interviewing": {"closed"}, "closed": set()}


def update_application_status(state_dir: str | Path, application_id: str, new_status: str) -> Application:
    path = state_paths(state_dir)["applications"] / f"{application_id}.json"
    if not path.exists():
        raise ValueError(f"Application not found: {application_id}")
    current = Application(**json.loads(path.read_text(encoding="utf-8")))
    if new_status not in ALLOWED_TRANSITIONS[current.status]:
        raise ValueError(f"Illegal status transition: {current.status} -> {new_status}")
    current.status, current.updated_at = new_status, datetime.now(timezone.utc).isoformat()
    path.write_text(json.dumps(current.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    return current
