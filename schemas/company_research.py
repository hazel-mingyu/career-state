from dataclasses import asdict, dataclass


@dataclass
class CompanyResearch:
    company_name: str
    job_id: str
    business_overview: str
    job_relevant_business: str
    ai_product_updates: list[dict]
    interview_relevance: list[str]
    sources: list[dict]
    retrieved_at: str
    fresh_until: str

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, value):
        required = {"company_name", "job_id", "business_overview", "job_relevant_business", "ai_product_updates", "interview_relevance", "sources", "retrieved_at", "fresh_until"}
        if set(value) != required:
            raise ValueError("CompanyResearch has invalid fields")
        if not value["sources"] or any(not item.get("title") or not item.get("url") or not item.get("publisher") or not item.get("accessed_at") for item in value["sources"]):
            raise ValueError("Company Research sources are incomplete")
        return cls(**value)
