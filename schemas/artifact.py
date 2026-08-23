from dataclasses import asdict, dataclass
from typing import Any


@dataclass
class Artifact:
    artifact_id: str
    artifact_type: str
    job_id: str
    application_id: str | None
    version: int
    created_at: str
    input_refs: dict[str, int]
    content: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
