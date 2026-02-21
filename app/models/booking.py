import enum
import uuid

from sqlalchemy import Column, String, Enum, ForeignKey, DateTime, func, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base


class BookingStatus(str, enum.Enum):
    CONFIRMED = "CONFIRMED"
    CANCELLED = "CANCELLED"
    COMPLETED = "COMPLETED"


class Booking(Base):
    __tablename__ = "bookings"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    resource_id = Column(UUID(as_uuid=True), ForeignKey("resources.id"), nullable=False, index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)

    # All timestamps stored in UTC (timezone-aware)
    start_utc = Column(DateTime(timezone=True), nullable=False, index=True)
    end_utc = Column(DateTime(timezone=True), nullable=False)

    # Effective end with buffer — used for conflict detection
    # = end_utc + 15 min buffer; stored so queries are simple
    effective_end_utc = Column(DateTime(timezone=True), nullable=False)

    status = Column(Enum(BookingStatus), nullable=False, default=BookingStatus.CONFIRMED)
    title = Column(String(300), nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    resource = relationship("Resource", back_populates="bookings")
    user = relationship("User", back_populates="bookings")
