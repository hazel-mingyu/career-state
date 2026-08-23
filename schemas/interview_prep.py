from dataclasses import asdict, dataclass
@dataclass
class InterviewPrep:
    job_id: str
    application_id: str
    job_focus: list[str]
    risk_areas: list[dict]
    resume_questions: list[dict]
    preparation_items: list[dict]
    def to_dict(self): return asdict(self)
    @classmethod
    def from_dict(cls, value):
        required = {"job_id", "application_id", "job_focus", "risk_areas", "resume_questions", "preparation_items"}
        if set(value) != required: raise ValueError("InterviewPrep has invalid fields")
        if any(item.get("priority") not in {"P0", "P1", "P2"} for item in value["preparation_items"]): raise ValueError("Interview Prep priority is invalid")
        return cls(**value)
