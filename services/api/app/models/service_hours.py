from __future__ import annotations

from sqlalchemy import CheckConstraint, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class ServiceHours(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """One weekly opening window per weekday, expressed in business-local minutes."""

    __tablename__ = "service_hours"
    __table_args__ = (
        UniqueConstraint("business_id", "weekday", name="uq_service_hours_weekday"),
        CheckConstraint("weekday BETWEEN 0 AND 6", name="ck_service_hours_weekday"),
        CheckConstraint(
            "opens_minute >= 0 AND opens_minute < closes_minute "
            "AND closes_minute <= 1440",
            name="ck_service_hours_window",
        ),
        CheckConstraint(
            "opens_minute % 15 = 0 AND closes_minute % 15 = 0",
            name="ck_service_hours_quarter_hour",
        ),
    )

    business_id: Mapped[str] = mapped_column(
        ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    weekday: Mapped[int] = mapped_column(Integer, nullable=False)
    opens_minute: Mapped[int] = mapped_column(Integer, nullable=False)
    closes_minute: Mapped[int] = mapped_column(Integer, nullable=False)

    business = relationship("Business", back_populates="service_hours")
