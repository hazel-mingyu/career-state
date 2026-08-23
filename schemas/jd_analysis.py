from dataclasses import asdict, dataclass

REQUIREMENT_CATEGORIES = {"capability", "experience", "knowledge", "skill", "credential", "availability"}


@dataclass
class Requirement:
    requirement_id: str
    category: str
    description: str
    importance: str
    evidence_expected: str
    is_hard_requirement: bool = False

    def __post_init__(self) -> None:
        if self.importance not in {"high", "medium", "low"}:
            raise ValueError(f"Invalid importance: {self.importance}")
        if self.category not in REQUIREMENT_CATEGORIES:
            raise ValueError(f"Invalid requirement category: {self.category}")


@dataclass
class JDAnalysis:
    job_id: str
    role_summary: str
    requirements: list[Requirement]

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, value: dict) -> "JDAnalysis":
        required = {"job_id", "role_summary", "requirements"}
        if set(value) != required:
            raise ValueError("JDAnalysis must contain exactly job_id, role_summary, and requirements")
        if not isinstance(value["requirements"], list):
            raise ValueError("requirements must be a list")
        return cls(value["job_id"], value["role_summary"], [Requirement(**item) for item in value["requirements"]])
