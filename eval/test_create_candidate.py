import json
from pathlib import Path
import pytest
from harness.router import WAIT_FOR_JOB, route
from tools.create_candidate import create_candidate
from tools.load_state import load_state


SKILL_PATH = Path(__file__).resolve().parents[1] / "skill" / "SKILL.md"


def valid_candidate():
    return {"profile": {"headline": "Product manager"}, "experiences": [{"experience_id": "exp-1", "text": "Explicitly provided experience."}], "evidence": []}


def test_create_candidate_writes_schema_valid_local_state(tmp_path):
    created = create_candidate(tmp_path, valid_candidate())
    saved = load_state(tmp_path)["candidate"]
    assert saved == created.to_dict()
    assert created.version == 1
    assert created.candidate_id


def test_create_candidate_reports_missing_fields_without_writing(tmp_path):
    with pytest.raises(ValueError, match="Missing candidate fields: experiences, profile"):
        create_candidate(tmp_path, {})
    assert not (tmp_path / "candidate.json").exists()


def test_candidate_rejects_evidence_with_unknown_experience_parent(tmp_path):
    candidate = valid_candidate()
    candidate["evidence"] = [{"evidence_id": "ev-1", "experience_id": "missing-exp", "type": "achievement", "statement": "Unsupported parent.", "skills": [], "source": "resume"}]
    with pytest.raises(ValueError, match="Evidence ev-1 references unknown experience_id: missing-exp"):
        create_candidate(tmp_path, candidate)
    assert not (tmp_path / "candidate.json").exists()


def test_candidate_accepts_evidence_with_a_real_experience_parent(tmp_path):
    candidate = valid_candidate()
    candidate["evidence"] = [{"evidence_id": "ev-1", "experience_id": "exp-1", "type": "achievement", "statement": "Supported parent.", "skills": [], "source": "resume"}]
    assert create_candidate(tmp_path, candidate).evidence[0].experience_id == "exp-1"


def test_load_state_rejects_a_persisted_orphan_evidence_parent(tmp_path):
    candidate = valid_candidate()
    candidate["evidence"] = [{"evidence_id": "ev-1", "experience_id": "missing-exp", "type": "achievement", "statement": "Unsupported parent.", "skills": [], "source": "resume"}]
    (tmp_path / "candidate.json").write_text(json.dumps({**candidate, "version": 1, "candidate_id": "candidate-1"}), encoding="utf-8")
    with pytest.raises(ValueError, match="Evidence ev-1 references unknown experience_id: missing-exp"):
        load_state(tmp_path)


def test_create_candidate_refuses_overwrite(tmp_path):
    first = create_candidate(tmp_path, valid_candidate())
    with pytest.raises(ValueError, match="refusing to overwrite"):
        create_candidate(tmp_path, valid_candidate())
    assert load_state(tmp_path)["candidate"]["candidate_id"] == first.candidate_id


def test_empty_state_preserves_harness_wait_for_job_and_skill_has_two_entrypoints():
    assert route({"candidate": None, "jobs": [], "applications": [], "artifacts": []}) == WAIT_FOR_JOB
    skill = SKILL_PATH.read_text(encoding="utf-8")
    assert "either provide a resume/confirmed experiences" in skill
    assert "or provide a target JD" in skill


def test_candidate_runtime_file_is_git_ignored():
    ignore = (Path(__file__).parents[1] / ".gitignore").read_text(encoding="utf-8")
    assert "state/candidate.json" in ignore
