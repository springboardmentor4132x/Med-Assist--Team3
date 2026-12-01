"""Database ORM model for persisted Module 5 Treatment & Advisory Plans."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import DateTime, ForeignKey, Integer, JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class RecommendationPlan(Base):
    """Stores comprehensive healthcare, preventive, lifestyle, and follow-up plans."""

    __tablename__ = "recommendation_plans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    predicted_disease: Mapped[str] = mapped_column(String(120), nullable=False)
    risk_category: Mapped[str] = mapped_column(String(40), nullable=False)
    recommended_specialist: Mapped[str] = mapped_column(String(160), nullable=False)
    follow_up_window: Mapped[str] = mapped_column(String(120), nullable=False)
    plan_payload: Mapped[dict[str, Any]] = mapped_column(
        JSON, nullable=False, default=dict
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
