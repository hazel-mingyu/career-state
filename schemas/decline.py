from dataclasses import asdict, dataclass

REASON_TYPES = {"evidence_gap", "knowledge_gap", "capability_gap", "hard_constraint", "direction_mismatch", "low_priority", "user_preference", "other"}
SOURCES = {"explicit_user", "derived_from_job_analysis"}


@dataclass
class Decline:
    job_id: str
    reason_type: str
    topic: str
    detail: str
    source: str
    created_at: str
    decline_id: str = ""

    def __post_init__(self):
        if self.reason_type not in REASON_TYPES or self.source not in SOURCES:
            raise ValueError("Invalid decline reason")

    def to_dict(self):
        return asdict(self)
