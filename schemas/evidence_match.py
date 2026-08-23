from dataclasses import asdict, dataclass


@dataclass
class Match:
    requirement_id: str
    status: str
    evidence_ids: list[str]
    reason: str
    basis: str = "evidence"

    def __post_init__(self) -> None:
        if self.status not in {"Strong", "Partial", "Missing", "Unsupported"}:
            raise ValueError(f"Invalid match status: {self.status}")
        if self.basis not in {"evidence", "candidate_profile"}:
            raise ValueError(f"Invalid match basis: {self.basis}")


@dataclass
class EvidenceMatch:
    job_id: str
    matches: list[Match]

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, value: dict) -> "EvidenceMatch":
        required = {"job_id", "matches"}
        if set(value) != required or not isinstance(value["matches"], list):
            raise ValueError("EvidenceMatch must contain exactly job_id and matches")
        return cls(value["job_id"], [Match(**item) for item in value["matches"]])
