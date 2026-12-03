from pydantic import BaseModel

from app.schemas.analysis import AnalysisSummary


class DayCount(BaseModel):
    date: str
    total: int
    phishing: int
    legitimo: int


class StatsResponse(BaseModel):
    total: int
    phishing: int
    legitimo: int
    phishing_percentage: float
    high_risk: int
    risk_distribution: dict[str, int]
    average_phishing_probability: float | None
    by_day: list[DayCount]
    days: int
    recent: list[AnalysisSummary]
