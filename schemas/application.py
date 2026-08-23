from dataclasses import asdict, dataclass

VALID_APPLICATION_STATUSES = {"preparing", "applied", "interviewing", "closed"}


@dataclass
class Application:
    application_id: str
    job_id: str
    status: str
    created_at: str
    updated_at: str

    def __post_init__(self) -> None:
        if self.status not in VALID_APPLICATION_STATUSES:
            raise ValueError(f"Invalid application status: {self.status}")

    def to_dict(self) -> dict:
        return asdict(self)
