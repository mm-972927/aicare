from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from app.core.database import get_db
from app.models.base import BloodRequest, BridgeRoster, User
from app.services.matching import find_donors
from app.services.notifications import send_urgent_notification, send_soft_notification

router = APIRouter()


class RequestCreate(BaseModel):
    patient_id: Optional[str] = None
    blood_group: str
    hospital: Optional[str] = None
    location: Optional[str] = None
    latitude: float
    longitude: float
    units_required: int = 1
    is_emergency: bool = False
    date_needed: Optional[datetime] = None


@router.post("/", status_code=201)
def create_request(
    data: RequestCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    req = BloodRequest(**data.model_dump())
    db.add(req)
    db.commit()
    db.refresh(req)

    # Find top donors
    donors = find_donors(
        db,
        blood_group=data.blood_group,
        lat=data.latitude,
        lon=data.longitude,
        is_emergency=data.is_emergency,
    )

    if not donors and data.is_emergency:
        req.escalated_to_admin = True
        req.status = "escalated"
        db.commit()
        return {"request": req, "matched_donors": [], "escalated": True}

    # Send notifications in background
    if data.is_emergency:
        background_tasks.add_task(
            _notify_donors_urgent, db, donors, data.blood_group,
            data.location or "your city", req.id
        )
    else:
        background_tasks.add_task(_notify_donors_soft, db, donors)

    req.status = "matched"
    db.commit()
    return {"request": req, "matched_donors": donors}


def _notify_donors_urgent(db, donors, blood_group, location, request_id):
    for d in donors[:5]:   # notify top 5 immediately
        donor = db.query(User).get(d["donor_id"])
        if donor:
            send_urgent_notification(db, donor, blood_group, location)


def _notify_donors_soft(db, donors):
    for d in donors:
        donor = db.query(User).get(d["donor_id"])
        if donor:
            send_soft_notification(db, donor)


@router.get("/")
def list_requests(
    status: Optional[str] = None,
    is_emergency: Optional[bool] = None,
    db: Session = Depends(get_db),
):
    q = db.query(BloodRequest)
    if status:
        q = q.filter(BloodRequest.status == status)
    if is_emergency is not None:
        q = q.filter(BloodRequest.is_emergency == is_emergency)
    return q.order_by(BloodRequest.created_at.desc()).limit(100).all()


@router.get("/{request_id}")
def get_request(request_id: int, db: Session = Depends(get_db)):
    req = db.query(BloodRequest).get(request_id)
    if not req:
        raise HTTPException(404, "Request not found")
    return req


@router.patch("/{request_id}/status")
def update_status(request_id: int, status: str, db: Session = Depends(get_db)):
    req = db.query(BloodRequest).get(request_id)
    if not req:
        raise HTTPException(404, "Not found")
    req.status = status
    db.commit()
    return req