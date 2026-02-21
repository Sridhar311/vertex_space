import uuid
from typing import Optional, List

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.database import get_db
from app.models.user import User, Role
from app.schemas.waitlist import WaitlistJoinRequest, WaitlistEntryRead, WaitlistOfferRead, WaitlistAcceptRequest
from app.services import waitlist_service

router = APIRouter(prefix="/waitlist", tags=["Waitlist"])


@router.post("/join", response_model=WaitlistEntryRead, status_code=201)
def join_waitlist(
    payload: WaitlistJoinRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return waitlist_service.join_waitlist(db, payload, current_user.id)


@router.post("/accept", response_model=dict)
def accept_offer(
    payload: WaitlistAcceptRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    booking = waitlist_service.accept_offer(db, payload.offer_id, current_user.id)
    return {
        "message": "Offer accepted. Booking confirmed.",
        "booking_id": str(booking.id),
        "start_utc": booking.start_utc.isoformat(),
        "end_utc": booking.end_utc.isoformat(),
    }


@router.get("", response_model=List[WaitlistEntryRead])
def list_waitlist(
    resource_id: Optional[uuid.UUID] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Regular users only see their own entries; admins see all for a resource
    user_id = None if current_user.role in (Role.ADMIN, Role.DEPT_ADMIN) else current_user.id
    return waitlist_service.list_waitlist(db, resource_id, user_id)


@router.get("/offers", response_model=List[WaitlistOfferRead])
def my_offers(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Returns all live (non-expired, non-accepted) offers for the current user."""
    from app.core.time_utils import utcnow
    from app.models.waitlist import WaitlistOffer, WaitlistEntry, WaitlistStatus
    now = utcnow()
    offers = (
        db.query(WaitlistOffer)
        .join(WaitlistEntry, WaitlistOffer.entry_id == WaitlistEntry.id)
        .filter(
            WaitlistEntry.user_id == current_user.id,
            WaitlistOffer.expires_at_utc > now,
            WaitlistOffer.is_accepted == "false",
        )
        .all()
    )
    return offers
