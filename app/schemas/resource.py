import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field
from app.models.resource import ResourceType


class ResourceCreate(BaseModel):
    name: str = Field(..., max_length=200)
    resource_type: ResourceType
    department_id: Optional[uuid.UUID] = None
    capacity: int = Field(1, ge=1)
    location: Optional[str] = Field(None, max_length=300)
    description: Optional[str] = None


class ResourceUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=200)
    resource_type: Optional[ResourceType] = None
    department_id: Optional[uuid.UUID] = None
    capacity: Optional[int] = Field(None, ge=1)
    location: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None


class ResourceFilter(BaseModel):
    resource_type: Optional[ResourceType] = None
    department_id: Optional[uuid.UUID] = None
    min_capacity: Optional[int] = None
    is_active: Optional[bool] = True


class ResourceRead(BaseModel):
    id: uuid.UUID
    name: str
    resource_type: ResourceType
    department_id: Optional[uuid.UUID]
    capacity: int
    location: Optional[str]
    description: Optional[str]
    is_active: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
