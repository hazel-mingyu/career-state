"""Read-model schema for presenting the current state of one Job.

This is deliberately not an Artifact: it is rebuilt from already-valid state at
read time and never causes a semantic task to run.
"""

from dataclasses import asdict, dataclass


@dataclass
class CurrentJobBrief:
    company: str
    role: str
    application_status: str | None
    strong_count: int
    partial_count: int
    evidence_insufficient_count: int
    top_strengths: list[str]
    top_gaps: list[str]
    resume_focus: list[str]
    current_stage_advice: list[str]
    next_action: str

    def to_dict(self) -> dict:
        return asdict(self)
