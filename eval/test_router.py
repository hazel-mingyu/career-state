from harness.router import NO_ACTION, RUN_ANALYZE_JOB_BUNDLE, RUN_EVIDENCE_MATCH, RUN_JD_ANALYSIS, RUN_RESUME_SUGGESTIONS, WAIT_FOR_CANDIDATE_PROFILE, WAIT_FOR_JOB_SELECTION, _valid_evidence, _valid_jd, _valid_resume, route
from harness.runner import get_next_task, run_next
from schemas.job import Job
from tools.create_job import create_job
from tools.load_state import load_state


def artifact(kind, version=1, app_id=None, candidate_version=1, job_version=1):
    refs = {"job_version": job_version} if kind == "jd_analysis" else {"candidate_version": candidate_version, "job_version": job_version, "jd_analysis_version": 1}
    return {"artifact_type": kind, "job_id": "j", "application_id": app_id, "version": version, "input_refs": refs, "content": {}}


def base():
    return {"candidate": {"version": 1}, "jobs": [{"job_id": "j", "version": 1}], "applications": [], "artifacts": []}


def test_router_does_not_repeat_valid_artifacts():
    state = base()
    assert route(state) == RUN_ANALYZE_JOB_BUNDLE
    state["artifacts"] = [artifact("jd_analysis")]
    assert route(state) == RUN_EVIDENCE_MATCH
    state["artifacts"].append(artifact("evidence_match"))
    assert route(state) != RUN_EVIDENCE_MATCH


def test_multiple_jobs_require_explicit_selection_and_never_default_to_first():
    state = {"candidate": None, "jobs": [{"job_id": "job-old", "version": 1}, {"job_id": "job-new", "version": 1}], "applications": [], "artifacts": [{"artifact_type": "jd_analysis", "job_id": "job-old", "version": 1, "input_refs": {"job_version": 1}, "content": {}}]}
    assert route(state) == WAIT_FOR_JOB_SELECTION
    assert route(state, job_id="job-new") == RUN_JD_ANALYSIS


def test_created_job_is_explicit_harness_target(tmp_path):
    old = Job("job-old", 1, "Old Co", "Old role", "Old JD", "now")
    new = Job("job-new", 1, "New Co", "New role", "New JD", "now")
    create_job(tmp_path, old)
    create_job(tmp_path, new)
    state = load_state(tmp_path)
    assert run_next(str(tmp_path), state, job_id=new.job_id) == RUN_JD_ANALYSIS
    assert get_next_task(state, job_id=new.job_id)["input"]["job_id"] == new.job_id
    assert not load_state(tmp_path)["artifacts"]


def test_missing_candidate_waits_after_jd_analysis_and_never_runs_evidence_or_resume():
    state = {"candidate": None, "jobs": [{"job_id": "j", "version": 1}], "applications": [], "artifacts": []}
    assert route(state) == RUN_JD_ANALYSIS
    state["artifacts"] = [artifact("jd_analysis")]
    assert route(state) == WAIT_FOR_CANDIDATE_PROFILE


def test_router_applied_is_no_action():
    state = base()
    state["artifacts"] = [artifact("jd_analysis"), artifact("evidence_match")]
    state["applications"] = [{"application_id": "a", "job_id": "j", "status": "applied"}]
    assert route(state) == NO_ACTION


def test_candidate_change_keeps_jd_analysis_valid_but_job_change_stales_it():
    state = base()
    state["artifacts"] = [artifact("jd_analysis")]
    state["candidate"]["version"] = 2
    assert route(state) == RUN_EVIDENCE_MATCH
    state["jobs"][0]["version"] = 2
    assert route(state) == RUN_ANALYZE_JOB_BUNDLE


def test_artifact_dependency_cascade_for_job_and_candidate_changes():
    state = base()
    jd = artifact("jd_analysis")
    evidence = artifact("evidence_match")
    resume = {"artifact_type": "resume_suggestions", "job_id": "j", "application_id": "a", "version": 1,
              "input_refs": {"candidate_version": 1, "job_version": 1, "jd_analysis_version": 1, "evidence_match_version": 1}, "content": {}}
    state["artifacts"] = [jd, evidence, resume]
    app = {"application_id": "a", "job_id": "j", "status": "preparing"}
    assert _valid_jd(jd, state["jobs"][0])
    assert _valid_evidence(evidence, state["candidate"], state["jobs"][0], state["artifacts"])
    assert _valid_resume(resume, state["candidate"], state["jobs"][0], app, state["artifacts"])
    state["jobs"][0]["version"] = 2
    assert not _valid_jd(jd, state["jobs"][0])
    assert not _valid_evidence(evidence, state["candidate"], state["jobs"][0], state["artifacts"])
    assert not _valid_resume(resume, state["candidate"], state["jobs"][0], app, state["artifacts"])
    state = base(); state["artifacts"] = [jd, evidence, resume]; state["candidate"]["version"] = 2
    assert _valid_jd(jd, state["jobs"][0])
    assert not _valid_evidence(evidence, state["candidate"], state["jobs"][0], state["artifacts"])
    assert not _valid_resume(resume, state["candidate"], state["jobs"][0], app, state["artifacts"])


def test_new_jd_analysis_version_requires_new_evidence_match_before_resume():
    state = base()
    jd_v1, evidence_v1 = artifact("jd_analysis", version=1), artifact("evidence_match", version=1)
    jd_v2 = artifact("jd_analysis", version=2)
    state["artifacts"] = [jd_v1, evidence_v1, jd_v2]
    state["applications"] = [{"application_id": "a", "job_id": "j", "status": "preparing"}]
    assert not _valid_evidence(evidence_v1, state["candidate"], state["jobs"][0], state["artifacts"])
    assert route(state) == RUN_EVIDENCE_MATCH


def test_resume_save_records_consistent_jd_and_evidence_versions(tmp_path):
    candidate = {"version": 1, "experiences": [{"experience_id": "exp-1", "text": "Original"}], "evidence": []}
    job = {"job_id": "j", "version": 1}
    jd = {"artifact_type": "jd_analysis", "job_id": "j", "version": 1, "input_refs": {"job_version": 1}, "content": {"job_id": "j", "requirements": []}}
    evidence = {"artifact_type": "evidence_match", "job_id": "j", "version": 1, "input_refs": {"candidate_version": 1, "job_version": 1, "jd_analysis_version": 1}, "content": {"job_id": "j", "matches": []}}
    state = {"candidate": candidate, "jobs": [job], "applications": [{"application_id": "a", "job_id": "j", "status": "preparing"}], "artifacts": [jd, evidence]}
    task = get_next_task(state, job_id="j")
    assert task["action"] == RUN_RESUME_SUGGESTIONS
    assert task["input"]["jd_analysis"] == jd["content"]
    assert task["input"]["evidence_match"] == evidence["content"]


def test_old_resume_is_stale_after_chain_updates_to_version_two():
    state = base()
    app = {"application_id": "a", "job_id": "j", "status": "preparing"}
    jd_v1, evidence_v1 = artifact("jd_analysis", version=1), artifact("evidence_match", version=1)
    resume_v1 = {"artifact_type": "resume_suggestions", "job_id": "j", "application_id": "a", "version": 1, "input_refs": {"candidate_version": 1, "job_version": 1, "jd_analysis_version": 1, "evidence_match_version": 1}, "content": {}}
    jd_v2, evidence_v2 = artifact("jd_analysis", version=2), artifact("evidence_match", version=2)
    evidence_v2["input_refs"]["jd_analysis_version"] = 2
    state["artifacts"] = [jd_v1, evidence_v1, resume_v1, jd_v2, evidence_v2]
    assert not _valid_resume(resume_v1, state["candidate"], state["jobs"][0], app, state["artifacts"])
