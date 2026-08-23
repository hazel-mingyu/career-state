"""Read the deterministic Current Job Brief for an explicitly selected Job."""

from pathlib import Path

from schemas.current_job_brief import CurrentJobBrief
from tools.load_state import load_state
from views.current_job_brief import build_current_job_brief


def get_current_job_brief(state_dir: str | Path, job_id: str | None = None) -> CurrentJobBrief:
    return build_current_job_brief(load_state(state_dir), job_id)
