import enum
import uuid

from sqlalchemy import Column, String, Enum, ForeignKey, DateTime, Integer, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base


class WaitlistStatus(str, enum.Enum):
    WAITING = "WAITING"
    OFFERED = "OFFERED"
    ACCEPTED = "ACCEPTED"
    EXPIRED = "EXPIRED"
    CANCELLED = "CANCELLED"


class WaitlistEntry(Base):
    """FIFO queue entry: one row per user-resource-slot combination."""
    __tablename__ = "waitlist_entries"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    resource_id = Column(UUID(as_uuid=True), ForeignKey("resources.id"), nullable=False, index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)

    # The desired slot (UTC) the user is waiting for
    desired_start_utc = Column(DateTime(timezone=True), nullable=False)
    desired_end_utc = Column(DateTime(timezone=True), nullable=False)

    # FIFO position (auto from created_at ordering, but explicit column helps)
    position = Column(Integer, nullable=False)

    status = Column(Enum(WaitlistStatus), nullable=False, default=WaitlistStatus.WAITING, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    resource = relationship("Resource", back_populates="waitlist_entries")
    user = relationship("User", back_populates="waitlist_entries")
    offer = relationship("WaitlistOffer", back_populates="entry", uselist=False)


class WaitlistOffer(Base):
    """
    When a slot becomes available, an offer is created for the next FIFO entry.
    The offer is valid for WAITLIST_OFFER_VALID_MINUTES (10 min).
    While an offer is live, that slot is blocked from regular booking.
    """
    __tablename__ = "waitlist_offers"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    entry_id = Column(UUID(as_uuid=True), ForeignKey("waitlist_entries.id"), nullable=False, unique=True)

    # Slot being offered (UTC)
    slot_start_utc = Column(DateTime(timezone=True), nullable=False)
    slot_end_utc = Column(DateTime(timezone=True), nullable=False)

    # Offer window (UTC)
    offered_at_utc = Column(DateTime(timezone=True), nullable=False)
    expires_at_utc = Column(DateTime(timezone=True), nullable=False)

    is_accepted = Column(String(10), nullable=False, default="false")
    accepted_at_utc = Column(DateTime(timezone=True), nullable=True)

    entry = relationship("WaitlistEntry", back_populates="offer")
