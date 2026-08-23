import json
from pathlib import Path
from typing import Any

from schemas.candidate import Candidate


def state_paths(state_dir: str | Path) -> dict[str, Path]:
    root = Path(state_dir)
    return {"root": root, "candidate": root / "candidate.json", "jobs": root / "jobs", "applications": root / "applications", "artifacts": root / "artifacts", "declines": root / "declines", "interviews": root / "interviews", "questions": root / "questions"}


def ensure_state_dirs(state_dir: str | Path) -> None:
    paths = state_paths(state_dir)
    for key in ("root", "jobs", "applications", "artifacts", "declines", "interviews", "questions"):
        paths[key].mkdir(parents=True, exist_ok=True)


def _read_json(path: Path) -> dict[str, Any] | None:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def load_state(state_dir: str | Path) -> dict[str, Any]:
    paths = state_paths(state_dir)
    ensure_state_dirs(state_dir)
    collect = lambda directory: [_read_json(path) for path in sorted(directory.glob("*.json"))]
    candidate = _read_json(paths["candidate"])
    if candidate is not None:
        candidate = Candidate.from_dict(candidate).to_dict()
    return {"candidate": candidate, "jobs": collect(paths["jobs"]), "applications": collect(paths["applications"]), "artifacts": collect(paths["artifacts"]), "declines": collect(paths["declines"]), "interviews": collect(paths["interviews"]), "questions": collect(paths["questions"])}
