import uuid
from datetime import datetime, date
from typing import Optional, List
from pydantic import BaseModel, Field, model_validator
from app.models.booking import BookingStatus


class BookingCreate(BaseModel):
    resource_id: uuid.UUID
    # Caller supplies times in UTC (ISO-8601 with Z / +00:00)
    start_utc: datetime
    end_utc: datetime
    title: Optional[str] = Field(None, max_length=300)
    notes: Optional[str] = None

    @model_validator(mode="after")
    def validate_times(self) -> "BookingCreate":
        if self.end_utc <= self.start_utc:
            raise ValueError("end_utc must be after start_utc")
        return self


class BookingRead(BaseModel):
    id: uuid.UUID
    resource_id: uuid.UUID
    user_id: uuid.UUID
    start_utc: datetime
    end_utc: datetime
    effective_end_utc: datetime
    status: BookingStatus
    title: Optional[str]
    notes: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class BookingCancelRequest(BaseModel):
    reason: Optional[str] = None


# ─── Best-Slot ────────────────────────────────────────────────────────────────

class BestSlotRequest(BaseModel):
    resource_type: Optional[str] = None        # filter by type
    department_id: Optional[uuid.UUID] = None  # filter by dept
    ist_date: date = Field(..., description="Date in IST (YYYY-MM-DD)")
    duration_minutes: int = Field(..., ge=15, le=480,
                                  description="Duration in minutes; must be multiple of 15")
    min_capacity: Optional[int] = Field(None, ge=1)

    @model_validator(mode="after")
    def validate_duration(self) -> "BestSlotRequest":
        if self.duration_minutes % 15 != 0:
            raise ValueError("duration_minutes must be a multiple of 15")
        return self


class SlotSuggestion(BaseModel):
    resource_id: uuid.UUID
    resource_name: str
    start_utc: datetime
    end_utc: datetime
    # Convenience: IST representation
    start_ist: str
    end_ist: str


class BestSlotResponse(BaseModel):
    slots: List[SlotSuggestion]
