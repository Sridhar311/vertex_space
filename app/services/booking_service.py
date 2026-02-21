"""
BookingService — production-grade booking logic.

Key rules enforced:
  1. start_utc and end_utc must be on the 15-minute grid (UTC).
  2. end_utc must be after start_utc.
  3. effective_end_utc = end_utc + 15-min buffer.
  4. Conflict detection: any CONFIRMED booking whose [start_utc, effective_end_utc)
     overlaps with [new_start, new_effective_end) is a conflict.
  5. Uses SELECT FOR UPDATE (row-locking) on the resource row before querying
     bookings to prevent concurrent double-booking.
"""
from datetime import timedelta, timezone
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.config import settings
from app.core.time_utils import is_on_grid, utcnow
from app.models.booking import Booking, BookingStatus
from app.models.resource import Resource
from app.models.user import User, Role
from app.models.waitlist import WaitlistEntry, WaitlistOffer, WaitlistStatus
from app.schemas.booking import BookingCreate

UTC = timezone.utc
BUFFER = timedelta(minutes=settings.BOOKING_BUFFER_MINUTES)


def _validate_slot(start_utc, end_utc) -> None:
    if not is_on_grid(start_utc):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="start_utc must be on a 15-minute grid boundary (e.g. :00, :15, :30, :45).",
        )
    if not is_on_grid(end_utc):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="end_utc must be on a 15-minute grid boundary.",
        )
    if end_utc <= start_utc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="end_utc must be strictly after start_utc.",
        )


def _check_conflicts(db: Session, resource_id: UUID, start_utc, effective_end) -> None:
    """
    A conflict exists when a CONFIRMED booking's [start, effective_end) overlaps
    with the requested [start, effective_end). Overlap condition (interval algebra):
        existing.start < requested.effective_end  AND  existing.effective_end > requested.start
    """
    conflict = (
        db.query(Booking)
        .filter(
            Booking.resource_id == resource_id,
            Booking.status == BookingStatus.CONFIRMED,
            Booking.start_utc < effective_end,
            Booking.effective_end_utc > start_utc,
        )
        .first()
    )
    if conflict:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"Resource already booked from {conflict.start_utc.isoformat()} "
                f"to {conflict.end_utc.isoformat()} "
                f"(effective end with buffer: {conflict.effective_end_utc.isoformat()})."
            ),
        )


def _check_live_waitlist_offers(db: Session, resource_id: UUID, start_utc, end_utc) -> None:
    """
    A live (unexpired) waitlist offer reserves a slot.
    Block regular bookings if there is a non-expired offer that overlaps.
    """
    now = utcnow()
    overlap = (
        db.query(WaitlistOffer)
        .join(WaitlistEntry, WaitlistOffer.entry_id == WaitlistEntry.id)
        .filter(
            WaitlistEntry.resource_id == resource_id,
            WaitlistOffer.expires_at_utc > now,
            WaitlistOffer.is_accepted == "false",
            WaitlistEntry.status == WaitlistStatus.OFFERED,
            WaitlistOffer.slot_start_utc < end_utc,
            WaitlistOffer.slot_end_utc > start_utc,
        )
        .first()
    )
    if overlap:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This slot is currently reserved for a waitlist offer. Please try again later.",
        )


def create_booking(db: Session, payload: BookingCreate, current_user: User) -> Booking:
    start = payload.start_utc.astimezone(UTC)
    end = payload.end_utc.astimezone(UTC)
    effective_end = end + BUFFER

    _validate_slot(start, end)

    # ── SELECT FOR UPDATE on resource row ──────────────────────────────────
    # Lock prevents two concurrent transactions from simultaneously passing
    # the conflict check. The resource row is the natural locking unit.
    resource = (
        db.query(Resource)
        .filter(Resource.id == payload.resource_id, Resource.is_active == "true")
        .with_for_update()          # acquires row-level lock
        .first()
    )
    if not resource:
        raise HTTPException(status_code=404, detail="Resource not found or inactive.")

    _check_conflicts(db, resource.id, start, effective_end)
    _check_live_waitlist_offers(db, resource.id, start, end)

    booking = Booking(
        resource_id=resource.id,
        user_id=current_user.id,
        start_utc=start,
        end_utc=end,
        effective_end_utc=effective_end,
        status=BookingStatus.CONFIRMED,
        title=payload.title,
        notes=payload.notes,
    )
    db.add(booking)
    db.commit()
    db.refresh(booking)
    return booking


def cancel_booking(db: Session, booking_id: UUID, current_user: User) -> Booking:
    booking = db.query(Booking).filter(Booking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found.")
    if booking.user_id != current_user.id and current_user.role not in (Role.ADMIN, Role.DEPT_ADMIN):
        raise HTTPException(status_code=403, detail="Not authorised to cancel this booking.")
    if booking.status != BookingStatus.CONFIRMED:
        raise HTTPException(status_code=400, detail=f"Booking is already {booking.status.value}.")

    booking.status = BookingStatus.CANCELLED
    db.commit()
    db.refresh(booking)

    # Notify waitlist on cancellation (non-blocking)
    _try_offer_waitlist(db, booking.resource_id, booking.start_utc, booking.end_utc)

    return booking


def _try_offer_waitlist(db: Session, resource_id: UUID, start_utc, end_utc) -> None:
    """
    After a cancellation, check if there is a WAITING entry that matches exactly
    and issue an offer to the first one in FIFO order.
    """
    from app.services.waitlist_service import issue_offer_for_slot  # avoid circular import
    issue_offer_for_slot(db, resource_id, start_utc, end_utc)


def list_bookings(db: Session, current_user: User, resource_id=None):
    q = db.query(Booking)
    if current_user.role == Role.USER:
        q = q.filter(Booking.user_id == current_user.id)
    if resource_id:
        q = q.filter(Booking.resource_id == resource_id)
    return q.order_by(Booking.start_utc).all()
