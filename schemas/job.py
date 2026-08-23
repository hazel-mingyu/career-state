from dataclasses import asdict, dataclass


@dataclass
class Job:
    job_id: str
    version: int
    company: str
    title: str
    jd_text: str
    created_at: str

    def to_dict(self) -> dict:
        return asdict(self)
