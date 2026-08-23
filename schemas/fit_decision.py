from dataclasses import asdict, dataclass


@dataclass
class ScoreExplanation:
    requirement_id: str
    importance_weight: int
    is_hard_requirement: bool
    match_status: str
    evidence_strength: float
    contribution: float


@dataclass
class FitDecision:
    job_id: str
    match_score: int
    apply_score: int
    level: str
    recommendation: str
    # Scoring availability: whether direction alignment contributed to Apply Score.
    direction_fit: str
    score_explanation: list[ScoreExplanation]
    # Semantic outcome: how the selected Job aligns with the Candidate target direction.
    direction_alignment: str = "unknown"
    direction_alignment_rationale: str = ""
    direction_alignment_evidence: list[str] = None

    def __post_init__(self) -> None:
        if not 0 <= self.match_score <= 100 or not 0 <= self.apply_score <= 100:
            raise ValueError("Scores must be integers from 0 to 100")
        if self.level not in {"high", "medium", "low"}:
            raise ValueError("Invalid fit level")
        if self.recommendation not in {"apply", "consider", "not_priority"}:
            raise ValueError("Invalid recommendation")
        if self.direction_fit not in {"known", "unknown"}:
            raise ValueError("Invalid direction fit state")
        if self.direction_alignment not in {"aligned", "partial", "mismatched", "unknown"}:
            raise ValueError("Invalid direction alignment")
        if self.direction_alignment in {"aligned", "partial", "mismatched"} and (not self.direction_alignment_rationale or not self.direction_alignment_evidence):
            raise ValueError("Direction alignment requires rationale and JD evidence")
        if self.direction_alignment_evidence is None: self.direction_alignment_evidence = []

    def to_dict(self) -> dict:
        return asdict(self)
