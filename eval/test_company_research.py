from datetime import datetime, timedelta, timezone
import importlib

import pytest

from schemas.artifact import Artifact
from schemas.job import Job
from tools.company_research import get_company_research_task, submit_company_research
from tools.create_job import create_job
from tools.save_artifact import save_artifact


def research(company_name="Co"):
    return {"company_name": company_name, "business_overview": "Official overview", "job_relevant_business": "Relevant", "ai_product_updates": [], "interview_relevance": ["Prepare"], "sources": [{"title": "Official", "url": "https://example.com", "publisher": company_name, "published_at": None, "accessed_at": "2026-08-23T00:00:00+00:00"}], "retrieved_at": "", "fresh_until": ""}


def test_company_research_requires_matching_company_and_reuses_same_job(tmp_path):
    create_job(tmp_path, Job("j", 1, "Co", "PM", "JD", "now"))
    with pytest.raises(ValueError, match="company_name does not match"):
        submit_company_research(tmp_path, "j", research("Other"))
    artifact = submit_company_research(tmp_path, "j", research())
    reused = get_company_research_task(tmp_path, "j")
    assert artifact.content["company_name"] == "Co" and reused["action"] == "NO_ACTION"
    assert reused["research"]["job_id"] == "j"


def test_company_research_does_not_reuse_job_specific_artifact_across_jobs(tmp_path):
    create_job(tmp_path, Job("job-a", 1, "Co", "AI PM", "AI JD", "now"))
    create_job(tmp_path, Job("job-b", 1, "Co", "Product Ops", "Ops JD", "now"))
    submit_company_research(tmp_path, "job-a", research())
    task = get_company_research_task(tmp_path, "job-b")
    assert task["action"] == "RUN_COMPANY_RESEARCH" and task["semantic_calls_required"] == 1


def test_stale_company_research_for_same_job_requires_new_research(tmp_path):
    create_job(tmp_path, Job("j", 1, "Co", "PM", "JD", "now"))
    now = datetime.now(timezone.utc)
    stale = {**research(), "job_id": "j", "retrieved_at": now.isoformat(), "fresh_until": (now - timedelta(seconds=1)).isoformat()}
    save_artifact(tmp_path, Artifact("stale", "company_research", "j", None, 1, now.isoformat(), {"job_version": 1}, stale))
    task = get_company_research_task(tmp_path, "j")
    assert task["action"] == "RUN_COMPANY_RESEARCH" and task["semantic_calls_required"] == 1


def test_company_research_submit_reuses_its_loaded_state_for_task_guard(tmp_path, monkeypatch):
    create_job(tmp_path, Job("j", 1, "Co", "PM", "JD", "now"))
    module = importlib.import_module("tools.company_research")
    original_load = module.load_state
    calls = 0

    def counted_load(state_dir):
        nonlocal calls
        calls += 1
        return original_load(state_dir)

    monkeypatch.setattr(module, "load_state", counted_load)
    module.submit_company_research(tmp_path, "j", research())
    assert calls == 1
