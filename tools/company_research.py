from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4
from schemas.artifact import Artifact
from schemas.company_research import CompanyResearch
from tools.load_state import load_state
from tools.save_artifact import save_artifact
TTL_DAYS=7


def _fresh(item):
    return datetime.fromisoformat(item["content"]["fresh_until"]) >= datetime.now(timezone.utc)


def _normalized_company_name(value):
    return value.strip().casefold() if isinstance(value, str) else ""


def _get_company_research_task(state, job_id: str):
    job = next(item for item in state["jobs"] if item["job_id"] == job_id)
    existing = [item for item in state["artifacts"] if item["artifact_type"] == "company_research" and item["job_id"] == job_id and item["input_refs"].get("job_version") == job["version"] and _normalized_company_name(item["content"]["company_name"]) == _normalized_company_name(job["company"]) and _fresh(item)]
    if existing:
        return {"action": "NO_ACTION", "research": max(existing, key=lambda item: item["version"])}
    return {"action": "RUN_COMPANY_RESEARCH", "job_id": job_id, "input": {"company": job["company"], "job": {"title": job["title"], "jd_text": job["jd_text"]}}, "semantic_calls_required": 1}


def get_company_research_task(state_dir: str|Path, job_id: str):
    return _get_company_research_task(load_state(state_dir), job_id)


def submit_company_research(state_dir: str|Path, job_id:str, result:dict):
    state = load_state(state_dir)
    job = next(item for item in state["jobs"] if item["job_id"] == job_id)
    task = _get_company_research_task(state, job_id)
    if task["action"] != "RUN_COMPANY_RESEARCH":
        raise ValueError("Company Research is still fresh")
    if _normalized_company_name(result.get("company_name")) != _normalized_company_name(job["company"]):
        raise ValueError("Company Research company_name does not match selected Job")
    now = datetime.now(timezone.utc)
    result = {**result, "job_id": job_id, "retrieved_at": now.isoformat(), "fresh_until": (now + timedelta(days=TTL_DAYS)).isoformat()}
    research = CompanyResearch.from_dict(result)
    version = max((item["version"] for item in state["artifacts"] if item["artifact_type"] == "company_research" and item["job_id"] == job_id), default=0) + 1
    artifact = Artifact(str(uuid4()), "company_research", job_id, None, version, now.isoformat(), {"job_version": job["version"]}, research.to_dict())
    return save_artifact(state_dir, artifact)
