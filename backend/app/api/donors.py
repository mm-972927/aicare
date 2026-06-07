from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from app.core.database import get_db
from app.models.base import User

router = APIRouter()


class DonorCreate(BaseModel):
    id: str
    name: Optional[str] = None
    phone: Optional[str] = None
    gender: Optional[str] = None
    blood_group: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    role: Optional[str] = None
    donor_type: Optional[str] = None


class DonorUpdate(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    eligibility_status: Optional[str] = None
    status: Optional[str] = None


@router.get("/")
def list_donors(
    blood_group: Optional[str] = None,
    status: Optional[str] = None,
    skip: int = 0,
    limit: int = Query(50, le=200),
    db: Session = Depends(get_db),
):
    q = db.query(User)
    if blood_group:
        q = q.filter(User.blood_group == blood_group)
    if status:
        q = q.filter(User.user_donation_active_status == status)
    total = q.count()
    donors = q.offset(skip).limit(limit).all()
    return {"total": total, "donors": donors}


@router.get("/{donor_id}")
def get_donor(donor_id: str, db: Session = Depends(get_db)):
    donor = db.query(User).get(donor_id)
    if not donor:
        raise HTTPException(404, "Donor not found")
    return donor


@router.post("/", status_code=201)
def create_donor(data: DonorCreate, db: Session = Depends(get_db)):
    if db.query(User).get(data.id):
        raise HTTPException(400, "Donor already exists")
    donor = User(**data.model_dump())
    db.add(donor)
    db.commit()
    db.refresh(donor)
    return donor


@router.patch("/{donor_id}")
def update_donor(donor_id: str, data: DonorUpdate, db: Session = Depends(get_db)):
    donor = db.query(User).get(donor_id)
    if not donor:
        raise HTTPException(404, "Donor not found")
    for k, v in data.model_dump(exclude_none=True).items():
        setattr(donor, k, v)
    db.commit()
    db.refresh(donor)
    return donor


@router.get("/{donor_id}/notifications")
def donor_notifications(donor_id: str, db: Session = Depends(get_db)):
    from app.models.base import NotificationLog
    logs = (
        db.query(NotificationLog)
        .filter(NotificationLog.user_id == donor_id)
        .order_by(NotificationLog.sent_at.desc())
        .limit(20)
        .all()
    )
    return logs