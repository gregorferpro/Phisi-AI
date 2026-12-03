"""Estadísticas calculadas a partir de los registros reales de SQLite."""

from collections import Counter
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.analysis import Analysis


def compute_stats(db: Session, days: int, tz_offset_minutes: int, user_id: int, recent_limit: int = 5) -> dict:
    mine = Analysis.user_id == user_id
    total = db.scalar(select(func.count(Analysis.id)).where(mine)) or 0
    by_result = dict(db.execute(select(Analysis.result, func.count()).where(mine).group_by(Analysis.result)).all())
    by_risk = dict(db.execute(select(Analysis.risk_level, func.count()).where(mine).group_by(Analysis.risk_level)).all())
    average = db.scalar(select(func.avg(Analysis.phishing_probability)).where(mine))

    # tz_offset_minutes sigue la convención de JavaScript getTimezoneOffset(): UTC - hora local.
    offset = timedelta(minutes=-tz_offset_minutes)
    today_local = (datetime.now(UTC).replace(tzinfo=None) + offset).date()
    first_day = today_local - timedelta(days=days - 1)
    start_utc = datetime.combine(first_day, datetime.min.time()) - offset

    rows = db.execute(
        select(Analysis.created_at, Analysis.result).where(mine, Analysis.created_at >= start_utc)
    ).all()
    counts: Counter = Counter()
    for created_at, result in rows:
        counts[((created_at + offset).date().isoformat(), result)] += 1

    by_day = []
    for index in range(days):
        day = (first_day + timedelta(days=index)).isoformat()
        phishing, legit = counts[(day, "phishing")], counts[(day, "legitimo")]
        by_day.append({"date": day, "total": phishing + legit, "phishing": phishing, "legitimo": legit})

    recent = db.scalars(
        select(Analysis).where(mine).order_by(Analysis.created_at.desc(), Analysis.id.desc()).limit(recent_limit)
    ).all()

    phishing = by_result.get("phishing", 0)
    return {
        "total": total,
        "phishing": phishing,
        "legitimo": by_result.get("legitimo", 0),
        "phishing_percentage": round(phishing / total * 100, 2) if total else 0.0,
        "high_risk": by_risk.get("alto", 0),
        "risk_distribution": {level: by_risk.get(level, 0) for level in ("bajo", "medio", "alto")},
        "average_phishing_probability": round(float(average), 4) if average is not None else None,
        "by_day": by_day,
        "days": days,
        "recent": recent,
    }
