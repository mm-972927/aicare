from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timezone, timedelta
from app.core.database import get_db
from app.models.base import Patient, BridgeRoster, User
from app.services.matching import find_donors
from app.core.config import DONORS_PER_BRIDGE, BRIDGE_CYCLE_MONTHS

router = APIRouter()


class PatientCreate(BaseModel):
    id: str
    blood_group: str
    gender: Optional[str] = None
    quantity_required: int = 1
    frequency_in_days: int = 21
    latitude: float
    longitude: float
    last_transfusion_date: Optional[datetime] = None
    expected_next_transfusion_date: Optional[datetime] = None


@router.post("/", status_code=201)
def create_patient(data: PatientCreate, db: Session = Depends(get_db)):
    if db.query(Patient).get(data.id):
        raise HTTPException(400, "Patient already exists")
    patient = Patient(**data.model_dump())
    db.add(patient)
    db.commit()
    db.refresh(patient)
    return patient


@router.get("/")
def list_patients(db: Session = Depends(get_db)):
    return db.query(Patient).filter(Patient.bridge_status == True).all()


@router.get("/{patient_id}")
def get_patient(patient_id: str, db: Session = Depends(get_db)):
    p = db.query(Patient).get(patient_id)
    if not p:
        raise HTTPException(404, "Patient not found")
    return p


@router.post("/{patient_id}/build-bridge")
def build_bridge(patient_id: str, db: Session = Depends(get_db)):
    """
    Pre-map 8–10 reliable donors for a 4-month cycle.
    Clears existing roster and rebuilds from current scores.
    """
    patient = db.query(Patient).get(patient_id)
    if not patient:
        raise HTTPException(404, "Patient not found")

    # Remove old roster for new cycle
    db.query(BridgeRoster).filter(BridgeRoster.patient_id == patient_id).delete()

    donors = find_donors(
        db,
        blood_group=patient.blood_group,
        lat=patient.latitude,
        lon=patient.longitude,
        limit=DONORS_PER_BRIDGE,
    )

    now = datetime.now(timezone.utc)
    cycle_end = now + timedelta(days=30 * BRIDGE_CYCLE_MONTHS)

    for rank, d in enumerate(donors, start=1):
        slot = BridgeRoster(
            patient_id=patient_id,
            donor_id=d["donor_id"],
            priority_rank=rank,
            score=d["final_score"],
            cycle_start=now,
            cycle_end=cycle_end,
        )
        db.add(slot)

    db.commit()
    return {"patient_id": patient_id, "mapped_donors": len(donors), "donors": donors}


@router.get("/{patient_id}/bridge")
def get_bridge(patient_id: str, db: Session = Depends(get_db)):
    """Get current donor bridge with status."""
    roster = (
        db.query(BridgeRoster)
        .filter(BridgeRoster.patient_id == patient_id)
        .order_by(BridgeRoster.priority_rank)
        .all()
    )
    result = []
    for slot in roster:
        donor = db.query(User).get(slot.donor_id)
        result.append({
            "rank": slot.priority_rank,
            "donor_id": slot.donor_id,
            "name": donor.name if donor else None,
            "blood_group": donor.blood_group if donor else None,
            "score": slot.score,
            "consent_status": slot.consent_status,
        })
    return result