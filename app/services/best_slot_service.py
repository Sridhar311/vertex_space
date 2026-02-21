"""
BestSlotService — finds the top-5 available booking slots.

Algorithm:
  1. Convert IST calendar date to UTC business-hours window:
       08:00 IST → UTC, 20:00 IST → UTC
  2. For each candidate resource (filtered by type / dept / capacity):
       a. Walk the 15-min grid from business_start to (business_end - duration).
       b. For each candidate start, compute end + buffer.
       c. Check if any CONFIRMED booking or live waitlist offer overlaps.
       d. If clean, record the slot.
  3. Return top 5 slots across all resources (earliest first).
"""
from datetime import datetime, timedelta
from typing import List

from sqlalchemy.orm import Session

from app.config import settings
from app.core.time_utils import IST, UTC, utcnow
from app.models.booking import Booking, BookingStatus
from app.models.resource import Resource, ResourceType
from app.models.waitlist import WaitlistEntry, WaitlistOffer, WaitlistStatus
from app.schemas.booking import BestSlotRequest, SlotSuggestion

BUFFER = timedelta(minutes=settings.BOOKING_BUFFER_MINUTES)
GRID = timedelta(minutes=settings.SLOT_GRID_MINUTES)
BIZ_START_H = settings.BUSINESS_START_HOUR     # 8
BIZ_END_H = settings.BUSINESS_END_HOUR         # 20
TOP_N = 5


def find_best_slots(db: Session, req: BestSlotRequest) -> List[SlotSuggestion]:
    # ── 1. Build UTC business-hour window for the requested IST date ──────
    ist_day_start = IST.localize(
        datetime(req.ist_date.year, req.ist_date.month, req.ist_date.day,
                 BIZ_START_H, 0, 0)
    )
    ist_day_end = IST.localize(
        datetime(req.ist_date.year, req.ist_date.month, req.ist_date.day,
                 BIZ_END_H, 0, 0)
    )
    biz_start_utc = ist_day_start.astimezone(UTC)
    biz_end_utc = ist_day_end.astimezone(UTC)
    duration = timedelta(minutes=req.duration_minutes)

    # ── 2. Query candidate resources ──────────────────────────────────────
    rq = db.query(Resource).filter(Resource.is_active == "true")
    if req.resource_type:
        # req.resource_type is a plain string from the schema; cast to enum
        rq = rq.filter(Resource.resource_type == ResourceType(req.resource_type))
    if req.department_id:
        rq = rq.filter(Resource.department_id == req.department_id)
    if req.min_capacity:
        rq = rq.filter(Resource.capacity >= req.min_capacity)
    resources = rq.all()

    # ── 3. Pre-fetch all confirmed bookings and live offers for the window ─
    window_end = biz_end_utc + duration + BUFFER
    now = utcnow()

    confirmed = (
        db.query(Booking)
        .filter(
            Booking.resource_id.in_([r.id for r in resources]),
            Booking.status == BookingStatus.CONFIRMED,
            Booking.start_utc < window_end,
            Booking.effective_end_utc > biz_start_utc,
        )
        .all()
    )
    live_offers = (
        db.query(WaitlistOffer)
        .join(WaitlistEntry, WaitlistOffer.entry_id == WaitlistEntry.id)
        .filter(
            WaitlistEntry.resource_id.in_([r.id for r in resources]),
            WaitlistOffer.expires_at_utc > now,
            WaitlistOffer.is_accepted == "false",
            WaitlistEntry.status == WaitlistStatus.OFFERED,
        )
        .all()
    )

    # Build per-resource blocked intervals
    blocked: dict[str, list[tuple]] = {str(r.id): [] for r in resources}
    for b in confirmed:
        blocked[str(b.resource_id)].append((b.start_utc, b.effective_end_utc))
    for o in live_offers:
        rid = str(o.entry.resource_id)
        blocked[rid].append((o.slot_start_utc, o.slot_end_utc + BUFFER))

    # ── 4. Walk the grid ──────────────────────────────────────────────────
    suggestions: List[SlotSuggestion] = []

    for resource in resources:
        rid = str(resource.id)
        intervals = blocked[rid]
        candidate = biz_start_utc

        while candidate + duration <= biz_end_utc:
            cand_end = candidate + duration
            eff_end = cand_end + BUFFER

            conflict = any(
                s < eff_end and e > candidate
                for s, e in intervals
            )
            if not conflict:
                suggestions.append(SlotSuggestion(
                    resource_id=resource.id,
                    resource_name=resource.name,
                    start_utc=candidate,
                    end_utc=cand_end,
                    start_ist=candidate.astimezone(IST).strftime("%Y-%m-%d %H:%M IST"),
                    end_ist=cand_end.astimezone(IST).strftime("%Y-%m-%d %H:%M IST"),
                ))
                if len(suggestions) >= TOP_N:
                    return suggestions

            candidate += GRID

    # Sort by start time across all resources and return top N
    suggestions.sort(key=lambda s: s.start_utc)
    return suggestions[:TOP_N]
