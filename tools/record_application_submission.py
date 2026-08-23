"""Record a user-confirmed submission and return its deterministic job feedback."""

from pathlib import Path

from schemas.current_job_brief import CurrentJobBrief
from tools.get_current_job_brief import get_current_job_brief
from tools.update_application_status import update_application_status


def record_application_submission(state_dir: str | Path, application_id: str) -> CurrentJobBrief:
    """Apply preparing -> applied, then reuse valid artifacts to build feedback.

    The existing transition tool remains the source of status-validation rules.
    No Harness task is run and this function never invokes semantic generation.
    """
    application = update_application_status(state_dir, application_id, "applied")
    return get_current_job_brief(state_dir, application.job_id)
