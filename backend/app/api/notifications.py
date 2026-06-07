from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from app.core.database import get_db
from app.models.base import User, NotificationLog, Patient, BridgeRoster
from app.services.notifications import (
    send_soft_notification, send_urgent_notification, record_response
)

router = APIRouter()


class DonorResponse(BaseModel):
    log_id: int
    response: str          # YES / NO / LATER / CALL ME


class ManualNotify(BaseModel):
    donor_id: str
    blood_group: Optional[str] = None
    location: Optional[str] = None
    is_emergency: bool = False
    dry_run: bool = False


@router.post("/respond")
def donor_respond(data: DonorResponse, db: Session = Depends(get_db)):
    """Record a donor's reply to a notification."""
    log = record_response(db, data.log_id, data.response)
    if not log:
        raise HTTPException(404, "Notification log not found")

    # Update bridge roster consent if this was a cycle notification
    if log.response == "YES":
        roster = (
            db.query(BridgeRoster)
            .filter(BridgeRoster.donor_id == log.user_id)
            .order_by(BridgeRoster.created_at.desc())
            .first()
        )
        if roster:
            roster.consent_status = "yes"
            db.commit()

    return {"status": "recorded", "response": log.response}


@router.post("/send")
def manual_send(data: ManualNotify, db: Session = Depends(get_db)):
    """Admin-triggered manual notification to a donor."""
    donor = db.query(User).get(data.donor_id)
    if not donor:
        raise HTTPException(404, "Donor not found")

    if data.is_emergency:
        result = send_urgent_notification(
            db, donor, data.blood_group or donor.blood_group,
            data.location or "your city", dry_run=data.dry_run
        )
    else:
        result = send_soft_notification(db, donor, dry_run=data.dry_run)

    return result


@router.post("/trigger-cycle/{patient_id}")
def trigger_cycle(patient_id: str, db: Session = Depends(get_db)):
    """
    Trigger soft notifications to all bridge donors for a patient.
    Called by EventBridge 15 days before expected transfusion.
    """
    roster = (
        db.query(BridgeRoster)
        .filter(BridgeRoster.patient_id == patient_id)
        .order_by(BridgeRoster.priority_rank)
        .all()
    )
    if not roster:
        raise HTTPException(404, "No bridge found for patient")

    results = []
    for slot in roster:
        donor = db.query(User).get(slot.donor_id)
        if donor:
            res = send_soft_notification(db, donor)
            results.append({"donor_id": slot.donor_id, "rank": slot.priority_rank, **res})

    return {"patient_id": patient_id, "notifications_sent": len(results), "results": results}


@router.get("/logs")
def notification_logs(
    user_id: Optional[str] = None,
    template: Optional[str] = None,
    db: Session = Depends(get_db),
):
    q = db.query(NotificationLog)
    if user_id:
        q = q.filter(NotificationLog.user_id == user_id)
    if template:
        q = q.filter(NotificationLog.template == template)
    return q.order_by(NotificationLog.sent_at.desc()).limit(100).all()