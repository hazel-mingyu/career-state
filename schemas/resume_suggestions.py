from dataclasses import asdict, dataclass


@dataclass
class ResumeSuggestion:
    experience_id: str
    action: str
    original_text: str
    suggested_text: str
    supporting_evidence_ids: list[str]
    target_requirement_ids: list[str]


@dataclass
class ResumeSuggestions:
    job_id: str
    suggestions: list[ResumeSuggestion]

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, value: dict) -> "ResumeSuggestions":
        required = {"job_id", "suggestions"}
        if set(value) != required or not isinstance(value["suggestions"], list):
            raise ValueError("ResumeSuggestions must contain exactly job_id and suggestions")
        return cls(value["job_id"], [ResumeSuggestion(**item) for item in value["suggestions"]])
