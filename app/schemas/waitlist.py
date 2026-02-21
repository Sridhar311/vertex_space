import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel
from app.models.waitlist import WaitlistStatus


class WaitlistJoinRequest(BaseModel):
    resource_id: uuid.UUID
    desired_start_utc: datetime
    desired_end_utc: datetime


class WaitlistEntryRead(BaseModel):
    id: uuid.UUID
    resource_id: uuid.UUID
    user_id: uuid.UUID
    desired_start_utc: datetime
    desired_end_utc: datetime
    position: int
    status: WaitlistStatus
    created_at: datetime

    model_config = {"from_attributes": True}


class WaitlistOfferRead(BaseModel):
    id: uuid.UUID
    entry_id: uuid.UUID
    slot_start_utc: datetime
    slot_end_utc: datetime
    offered_at_utc: datetime
    expires_at_utc: datetime
    is_accepted: str

    model_config = {"from_attributes": True}


class WaitlistAcceptRequest(BaseModel):
    offer_id: uuid.UUID
