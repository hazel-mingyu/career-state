from pathlib import Path


SKILL_PATH = Path(__file__).resolve().parents[1] / "skill" / "SKILL.md"


def test_jd_protocol_requires_explicit_fields_and_preserves_raw_text():
    skill = SKILL_PATH.read_text(encoding="utf-8")
    assert all(field in skill for field in ("company", "title", "jd_text"))
    assert "Preserve the raw user-provided JD" in skill
    assert "ask for the missing field" in skill


def test_multi_job_protocol_requires_user_selection():
    skill = SKILL_PATH.read_text(encoding="utf-8")
    assert "more than one Job exists" in skill
    assert "do not infer from list order" in skill
