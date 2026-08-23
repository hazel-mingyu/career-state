from schemas.job import Job
from tools.create_job import create_job
from tools.record_decline import record_decline
from tools.load_state import load_state
from views.decline_patterns import build_decline_pattern_view

def test_distinct_job_counts_drive_observation_suspected_and_recurring(tmp_path):
    for index in range(3):
        job_id = f"j{index}"; create_job(tmp_path, Job(job_id, 1, "Co", "PM", "JD", "now")); record_decline(tmp_path, job_id, "direction_mismatch", "algorithm", "偏算法", "explicit_user")
    pattern = build_decline_pattern_view(load_state(tmp_path))["patterns"][0]
    assert pattern["occurrence_count"] == 3 and pattern["status"] == "recurring_pattern"
    assert pattern["recommendation_type"] == "search_direction"

def test_hard_constraints_map_to_filters_not_capability(tmp_path):
    for index in range(2):
        job_id = f"h{index}"; create_job(tmp_path, Job(job_id, 1, "Co", "PM", "JD", "now")); record_decline(tmp_path, job_id, "hard_constraint", "4 days", "无法到岗", "explicit_user")
    pattern = build_decline_pattern_view(load_state(tmp_path))["patterns"][0]
    assert pattern["status"] == "suspected_pattern" and pattern["recommendation_type"] == "search_filter"
