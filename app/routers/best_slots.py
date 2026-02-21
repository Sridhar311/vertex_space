from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.database import get_db
from app.models.user import User
from app.schemas.booking import BestSlotRequest, BestSlotResponse
from app.services.best_slot_service import find_best_slots

router = APIRouter(prefix="/best-slots", tags=["Best Slots"])


@router.post("", response_model=BestSlotResponse)
def best_slots(
    payload: BestSlotRequest,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """
    Given an IST date and duration (multiples of 15 min), returns the top-5
    earliest available slots across matching resources, in UTC.
    Business hours searched: 08:00–20:00 IST.
    """
    slots = find_best_slots(db, payload)
    return BestSlotResponse(slots=slots)
