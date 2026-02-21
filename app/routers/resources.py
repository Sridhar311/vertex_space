import uuid
from typing import Optional, List

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, require_dept_admin_or_above
from app.database import get_db
from app.models.resource import Resource, ResourceType
from app.models.user import User
from app.schemas.resource import ResourceCreate, ResourceUpdate, ResourceRead

router = APIRouter(prefix="/resources", tags=["Resources"])


@router.post("", response_model=ResourceRead, status_code=201)
def create_resource(
    payload: ResourceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_dept_admin_or_above),
):
    resource = Resource(**payload.model_dump())
    db.add(resource)
    db.commit()
    db.refresh(resource)
    return resource


@router.get("", response_model=List[ResourceRead])
def list_resources(
    resource_type: Optional[ResourceType] = Query(None),
    department_id: Optional[uuid.UUID] = Query(None),
    min_capacity: Optional[int] = Query(None, ge=1),
    is_active: Optional[bool] = Query(True),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    q = db.query(Resource)
    if resource_type:
        q = q.filter(Resource.resource_type == resource_type)
    if department_id:
        q = q.filter(Resource.department_id == department_id)
    if min_capacity:
        q = q.filter(Resource.capacity >= min_capacity)
    if is_active is not None:
        q = q.filter(Resource.is_active == str(is_active).lower())
    return q.order_by(Resource.name).all()


@router.get("/{resource_id}", response_model=ResourceRead)
def get_resource(
    resource_id: uuid.UUID,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    r = db.query(Resource).filter(Resource.id == resource_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Resource not found.")
    return r


@router.patch("/{resource_id}", response_model=ResourceRead)
def update_resource(
    resource_id: uuid.UUID,
    payload: ResourceUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_dept_admin_or_above),
):
    r = db.query(Resource).filter(Resource.id == resource_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Resource not found.")
    update_data = payload.model_dump(exclude_unset=True)
    if "is_active" in update_data:
        update_data["is_active"] = str(update_data["is_active"]).lower()
    for key, val in update_data.items():
        setattr(r, key, val)
    db.commit()
    db.refresh(r)
    return r


@router.delete("/{resource_id}", status_code=204)
def delete_resource(
    resource_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_dept_admin_or_above),
):
    r = db.query(Resource).filter(Resource.id == resource_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Resource not found.")
    # Soft-delete
    r.is_active = "false"
    db.commit()
