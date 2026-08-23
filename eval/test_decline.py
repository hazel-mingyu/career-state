from datetime import datetime, timezone
import pytest
from schemas.application import Application
from schemas.job import Job
from tools.create_application import create_application
from tools.create_job import create_job
from tools.record_decline import record_decline
from tools.load_state import load_state
from tools.update_application_status import update_application_status

def test_explicit_decline_is_idempotent_and_separate_from_preferences(tmp_path):
    create_job(tmp_path, Job("j", 1, "Co", "Algorithm PM", "JD", "now"))
    first = record_decline(tmp_path, "j", "direction_mismatch", "algorithm", "太偏算法", "explicit_user")
    second = record_decline(tmp_path, "j", "direction_mismatch", "algorithm", "太偏算法", "explicit_user")
    assert first.created_at == second.created_at
    state = load_state(tmp_path)
    assert len(state["declines"]) == 1 and state["declines"][0]["source"] == "explicit_user"

def test_applied_job_is_not_misrecorded_as_pre_submission_decline(tmp_path):
    create_job(tmp_path, Job("j", 1, "Co", "PM", "JD", "now"))
    now = datetime.now(timezone.utc).isoformat()
    create_application(tmp_path, Application("a", "j", "preparing", now, now))
    update_application_status(tmp_path, "a", "applied")
    with pytest.raises(ValueError, match="Cannot record"):
        record_decline(tmp_path, "j")


def test_preparing_decline_closes_once_and_keeps_artifacts(tmp_path):
    create_job(tmp_path, Job("j", 1, "Co", "PM", "JD", "now"))
    now = datetime.now(timezone.utc).isoformat()
    create_application(tmp_path, Application("a", "j", "preparing", now, now))
    first = record_decline(tmp_path, "j", "low_priority", "fit", "暂不考虑", "explicit_user")
    state = load_state(tmp_path)
    assert state["applications"][0]["status"] == "closed"
    assert len(state["declines"]) == 1
    second = record_decline(tmp_path, "j", "low_priority", "fit", "暂不考虑", "explicit_user")
    assert second.created_at == first.created_at
    assert load_state(tmp_path)["applications"][0]["status"] == "closed"


def test_distinct_declines_for_one_job_do_not_overwrite_each_other(tmp_path):
    create_job(tmp_path, Job("j", 1, "Co", "PM", "JD", "now"))
    first = record_decline(tmp_path, "j", "low_priority", "compensation", "预算不匹配", "explicit_user")
    second = record_decline(tmp_path, "j", "low_priority", "location", "地点不合适", "explicit_user")
    state = load_state(tmp_path)
    assert {item["decline_id"] for item in state["declines"]} == {first.decline_id, second.decline_id}
