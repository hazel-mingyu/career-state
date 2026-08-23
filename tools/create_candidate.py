import json
from pathlib import Path
from uuid import uuid4
from schemas.candidate import Candidate
from tools.load_state import ensure_state_dirs, state_paths


def create_candidate(state_dir: str | Path, candidate: Candidate | dict) -> Candidate:
    """Create one local Candidate profile without overwriting an existing profile."""
    ensure_state_dirs(state_dir)
    path = state_paths(state_dir)["candidate"]
    if path.exists():
        raise ValueError("Candidate already exists; refusing to overwrite")
    try:
        if isinstance(candidate, Candidate):
            validated = Candidate.from_dict(candidate.to_dict())
        else:
            value = dict(candidate)
            value.setdefault("candidate_id", str(uuid4()))
            value.setdefault("version", 1)
            validated = Candidate.from_dict(value)
    except (TypeError, ValueError) as error:
        raise ValueError(f"Candidate validation failed: {error}") from error
    path.write_text(json.dumps(validated.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    return validated
