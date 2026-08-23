from datetime import datetime, timezone
import importlib
import pytest
from schemas.application import Application
from tools.create_application import create_application
from tools.create_job import create_job
from schemas.job import Job
from tools.load_state import load_state
from tools.start_application_preparation import start_application_preparation
from tools.update_application_status import update_application_status


def test_legal_and_illegal_transitions(tmp_path):
    create_job(tmp_path, Job("job-1", 1, "Co", "PM", "JD", "now"))
    now = datetime.now(timezone.utc).isoformat()
    create_application(tmp_path, Application("app-1", "job-1", "preparing", now, now))
    assert update_application_status(tmp_path, "app-1", "applied").status == "applied"
    with pytest.raises(ValueError, match="Illegal status transition"):
        update_application_status(tmp_path, "app-1", "closed")


def test_application_creation_requires_an_existing_job_and_leaves_no_state(tmp_path):
    now = datetime.now(timezone.utc).isoformat()
    with pytest.raises(ValueError, match="Application job not found"):
        create_application(tmp_path, Application("app-1", "missing-job", "preparing", now, now))
    with pytest.raises(ValueError, match="Job not found"):
        start_application_preparation(tmp_path, "missing-job")
    assert load_state(tmp_path)["applications"] == []


@pytest.mark.parametrize("status", ["applied", "interviewing", "closed"])
def test_new_application_must_start_preparing(tmp_path, status):
    create_job(tmp_path, Job("job-1", 1, "Co", "PM", "JD", "now"))
    now = datetime.now(timezone.utc).isoformat()
    with pytest.raises(ValueError, match="must start in preparing"):
        create_application(tmp_path, Application("app-1", "job-1", status, now, now))
    assert load_state(tmp_path)["applications"] == []


@pytest.mark.parametrize("status", ["applied", "interviewing", "closed"])
def test_historical_terminal_and_in_progress_applications_still_load(tmp_path, status):
    applications = tmp_path / "applications"
    applications.mkdir()
    now = datetime.now(timezone.utc).isoformat()
    (applications / "app-1.json").write_text(f'{{"application_id":"app-1","job_id":"job-1","status":"{status}","created_at":"{now}","updated_at":"{now}"}}', encoding="utf-8")
    assert load_state(tmp_path)["applications"][0]["status"] == status


def test_start_application_preparation_reuses_its_loaded_state_once_before_refresh(tmp_path, monkeypatch):
    create_job(tmp_path, Job("job-1", 1, "Co", "PM", "JD", "now"))
    original_load = load_state
    calls = 0

    def counted_load(state_dir):
        nonlocal calls
        calls += 1
        return original_load(state_dir)

    start_tool = importlib.import_module("tools.start_application_preparation")
    create_tool = importlib.import_module("tools.create_application")
    monkeypatch.setattr(start_tool, "load_state", counted_load)
    monkeypatch.setattr(create_tool, "load_state", counted_load)
    result = start_tool.start_application_preparation(tmp_path, "job-1")
    assert result["application"]["status"] == "preparing" and calls == 2
