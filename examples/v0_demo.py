"""Run from repository root: python examples/v0_demo.py"""
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from harness.runner import get_next_task
from skills.jd_analysis import run_mock
from skills.evidence_match import run_mock as run_mock_evidence_match
from skills.resume_suggestions import run_mock as run_mock_resume_suggestions
from schemas.application import Application
from schemas.job import Job
from tools.create_application import create_application
from tools.create_job import create_job
from tools.load_state import ensure_state_dirs, load_state
from tools.submit_evidence_match import submit_evidence_match
from tools.submit_jd_analysis import submit_jd_analysis
from tools.submit_resume_suggestions import submit_resume_suggestions
from tools.update_application_status import update_application_status


def main() -> None:
    demo_state = ROOT / ".demo_state"
    if demo_state.exists():
        shutil.rmtree(demo_state)
    ensure_state_dirs(demo_state)
    candidate = json.loads((ROOT / "eval/fixtures/candidate_mock.json").read_text(encoding="utf-8"))
    (demo_state / "candidate.json").write_text(json.dumps(candidate, indent=2), encoding="utf-8")
    job_data = json.loads((ROOT / "eval/fixtures/job_mock.json").read_text(encoding="utf-8"))
    create_job(demo_state, Job(**job_data))
    task = get_next_task(load_state(demo_state), job_id="job-demo")
    assert task["action"] == "RUN_JD_ANALYSIS"
    submit_jd_analysis(demo_state, "job-demo", run_mock(task["input"]))
    print("RUN_JD_ANALYSIS")
    task = get_next_task(load_state(demo_state), job_id="job-demo")
    assert task["action"] == "RUN_EVIDENCE_MATCH"
    submit_evidence_match(demo_state, "job-demo", run_mock_evidence_match(**task["input"]))
    print("RUN_EVIDENCE_MATCH")
    now = datetime.now(timezone.utc).isoformat()
    create_application(demo_state, Application("app-demo", "job-demo", "preparing", now, now))
    task = get_next_task(load_state(demo_state), job_id="job-demo")
    assert task["action"] == "RUN_RESUME_SUGGESTIONS"
    submit_resume_suggestions(demo_state, "job-demo", run_mock_resume_suggestions(**task["input"]))
    print("RUN_RESUME_SUGGESTIONS")
    update_application_status(demo_state, "app-demo", "applied")
    assert get_next_task(load_state(demo_state), job_id="job-demo")["action"] == "NO_ACTION"
    print("NO_ACTION")


if __name__ == "__main__":
    main()
