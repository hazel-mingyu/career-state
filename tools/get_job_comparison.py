from pathlib import Path
from tools.load_state import load_state
from views.job_comparison import build_job_comparison_view


def get_job_comparison(state_dir: str | Path, job_ids: list[str] | None = None) -> dict:
    return build_job_comparison_view(load_state(state_dir), job_ids)
