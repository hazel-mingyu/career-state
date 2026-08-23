from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class Evidence:
    evidence_id: str
    experience_id: str
    type: str
    statement: str
    skills: list[str]
    source: str


@dataclass
class Candidate:
    candidate_id: str
    version: int
    profile: dict[str, Any]
    experiences: list[dict[str, Any]]
    evidence: list[Evidence] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not isinstance(self.candidate_id, str) or not self.candidate_id:
            raise ValueError("candidate_id must be a non-empty string")
        if not isinstance(self.version, int) or self.version < 1:
            raise ValueError("version must be a positive integer")
        if not isinstance(self.profile, dict):
            raise ValueError("profile must be an object")
        if not isinstance(self.experiences, list) or not all(isinstance(item, dict) for item in self.experiences):
            raise ValueError("experiences must be a list of objects")
        experience_ids = {item.get("experience_id") for item in self.experiences}
        for item in self.evidence:
            if item.experience_id not in experience_ids:
                raise ValueError(
                    f"Evidence {item.evidence_id} references unknown experience_id: {item.experience_id}"
                )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> "Candidate":
        if not isinstance(value, dict):
            raise ValueError("Candidate input must be an object")
        missing = {"candidate_id", "version", "profile", "experiences"} - set(value)
        if missing:
            raise ValueError(f"Missing candidate fields: {', '.join(sorted(missing))}")
        if "evidence" in value and not isinstance(value["evidence"], list):
            raise ValueError("evidence must be a list")
        return cls(**{**value, "evidence": [Evidence(**item) for item in value.get("evidence", [])]})
