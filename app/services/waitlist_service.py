"""
WaitlistService — FIFO queue with timed offers.

Rules:
  - FIFO ordering is by created_at within the same (resource, slot).
  - When a slot opens up (booking cancelled), the first WAITING entry gets an offer.
  - The offer is valid for WAITLIST_OFFER_VALID_MINUTES (10 minutes).
  - While an offer is live, the slot is blocked for regular bookings.
  - If offer expires without acceptance, the next WAITING entry is promoted.
"""
from datetime import timedelta
from typing import Optional
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.config import settings
from app.core.time_utils import utcnow
from app.models.waitlist import WaitlistEntry, WaitlistOffer, WaitlistStatus
from app.models.booking import Booking, BookingStatus
from app.models.resource import Resource
from app.schemas.waitlist import WaitlistJoinRequest

OFFER_DURATION = timedelta(minutes=settings.WAITLIST_OFFER_VALID_MINUTES)
BOOKING_BUFFER = timedelta(minutes=settings.BOOKING_BUFFER_MINUTES)


def join_waitlist(db: Session, payload: WaitlistJoinRequest, user_id: UUID) -> WaitlistEntry:
    resource = db.query(Resource).filter(
        Resource.id == payload.resource_id, Resource.is_active == "true"
    ).first()
    if not resource:
        raise HTTPException(status_code=404, detail="Resource not found.")

    # Prevent duplicate entry for same user+resource+slot
    existing = db.query(WaitlistEntry).filter(
        WaitlistEntry.resource_id == payload.resource_id,
        WaitlistEntry.user_id == user_id,
        WaitlistEntry.desired_start_utc == payload.desired_start_utc,
        WaitlistEntry.desired_end_utc == payload.desired_end_utc,
        WaitlistEntry.status.in_([WaitlistStatus.WAITING, WaitlistStatus.OFFERED]),
    ).first()
    if existing:
        raise HTTPException(status_code=409, detail="Already on waitlist for this slot.")

    # Compute FIFO position: count existing WAITING/OFFERED entries for this slot
    position = db.query(WaitlistEntry).filter(
        WaitlistEntry.resource_id == payload.resource_id,
        WaitlistEntry.desired_start_utc == payload.desired_start_utc,
        WaitlistEntry.desired_end_utc == payload.desired_end_utc,
        WaitlistEntry.status.in_([WaitlistStatus.WAITING, WaitlistStatus.OFFERED]),
    ).count() + 1

    entry = WaitlistEntry(
        resource_id=payload.resource_id,
        user_id=user_id,
        desired_start_utc=payload.desired_start_utc,
        desired_end_utc=payload.desired_end_utc,
        position=position,
        status=WaitlistStatus.WAITING,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


def issue_offer_for_slot(
    db: Session, resource_id: UUID, slot_start, slot_end
) -> Optional[WaitlistOffer]:
    """
    Called when a slot opens up. Finds the first WAITING entry for that slot
    and issues an offer.
    """
    # Expire stale offers first
    _expire_stale_offers(db)

    entry = (
        db.query(WaitlistEntry)
        .filter(
            WaitlistEntry.resource_id == resource_id,
            WaitlistEntry.desired_start_utc == slot_start,
            WaitlistEntry.desired_end_utc == slot_end,
            WaitlistEntry.status == WaitlistStatus.WAITING,
        )
        .order_by(WaitlistEntry.created_at)   # FIFO
        .first()
    )
    if not entry:
        return None

    now = utcnow()
    offer = WaitlistOffer(
        entry_id=entry.id,
        slot_start_utc=slot_start,
        slot_end_utc=slot_end,
        offered_at_utc=now,
        expires_at_utc=now + OFFER_DURATION,
        is_accepted="false",
    )
    entry.status = WaitlistStatus.OFFERED
    db.add(offer)
    db.commit()
    db.refresh(offer)
    return offer


def accept_offer(db: Session, offer_id: UUID, user_id: UUID) -> Booking:
    """User accepts a waitlist offer → creates a confirmed booking."""
    now = utcnow()
    offer = db.query(WaitlistOffer).filter(WaitlistOffer.id == offer_id).first()
    if not offer:
        raise HTTPException(status_code=404, detail="Offer not found.")
    if offer.is_accepted == "true":
        raise HTTPException(status_code=400, detail="Offer already accepted.")
    if offer.expires_at_utc <= now:
        _expire_offer(db, offer)
        raise HTTPException(status_code=410, detail="Offer has expired.")

    entry = offer.entry
    if entry.user_id != user_id:
        raise HTTPException(status_code=403, detail="This offer belongs to another user.")

    # Create the booking (simplified — no re-lock needed; offer already blocked the slot)
    booking = Booking(
        resource_id=entry.resource_id,
        user_id=user_id,
        start_utc=offer.slot_start_utc,
        end_utc=offer.slot_end_utc,
        effective_end_utc=offer.slot_end_utc + BOOKING_BUFFER,
        status=BookingStatus.CONFIRMED,
        title="Waitlist booking",
    )
    db.add(booking)

    offer.is_accepted = "true"
    offer.accepted_at_utc = now
    entry.status = WaitlistStatus.ACCEPTED

    db.commit()
    db.refresh(booking)
    return booking


def _expire_offer(db: Session, offer: WaitlistOffer) -> None:
    entry = offer.entry
    entry.status = WaitlistStatus.EXPIRED
    db.commit()


def _expire_stale_offers(db: Session) -> None:
    """Mark all expired (past deadline, not accepted) offers as EXPIRED."""
    now = utcnow()
    stale = (
        db.query(WaitlistOffer)
        .join(WaitlistEntry, WaitlistOffer.entry_id == WaitlistEntry.id)
        .filter(
            WaitlistOffer.expires_at_utc <= now,
            WaitlistOffer.is_accepted == "false",
            WaitlistEntry.status == WaitlistStatus.OFFERED,
        )
        .all()
    )
    for offer in stale:
        offer.entry.status = WaitlistStatus.EXPIRED
    if stale:
        db.commit()


def list_waitlist(db: Session, resource_id: Optional[UUID], user_id: Optional[UUID]):
    q = db.query(WaitlistEntry)
    if resource_id:
        q = q.filter(WaitlistEntry.resource_id == resource_id)
    if user_id:
        q = q.filter(WaitlistEntry.user_id == user_id)
    return q.order_by(WaitlistEntry.created_at).all()
