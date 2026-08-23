import json
from pathlib import Path
from schemas.artifact import Artifact
from tools.load_state import ensure_state_dirs, state_paths


def save_artifact(state_dir: str | Path, artifact: Artifact) -> Artifact:
    ensure_state_dirs(state_dir)
    path = state_paths(state_dir)["artifacts"] / f"{artifact.artifact_id}.json"
    path.write_text(json.dumps(artifact.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    return artifact
