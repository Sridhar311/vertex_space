import enum
import uuid

from sqlalchemy import Column, String, Enum, ForeignKey, Integer, DateTime, func, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base


class ResourceType(str, enum.Enum):
    ROOM = "ROOM"
    DESK = "DESK"
    PARKING = "PARKING"


class Resource(Base):
    __tablename__ = "resources"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(200), nullable=False)
    resource_type = Column(Enum(ResourceType), nullable=False, index=True)
    department_id = Column(UUID(as_uuid=True), ForeignKey("departments.id"), nullable=True)
    capacity = Column(Integer, nullable=False, default=1)
    location = Column(String(300), nullable=True)
    description = Column(Text, nullable=True)
    is_active = Column(String(10), nullable=False, default="true")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    department = relationship("Department", back_populates="resources")
    bookings = relationship("Booking", back_populates="resource")
    waitlist_entries = relationship("WaitlistEntry", back_populates="resource")
