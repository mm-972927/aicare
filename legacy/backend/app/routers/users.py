# app/routers/users.py
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from app.database import SessionLocal
from app import models, schemas

# EXACT IMPORTS AS PER YOUR LOCAL MANAGEMENT STEP
from app.local.sagemaker_rank import sagemaker_ranker
from app.local.kinesis_stream import telemetry_stream

router = APIRouter(
    prefix="/users",
    tags=["User Profiles & Registrations"]
)

# Database Session Injection Dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/", response_model=schemas.UserResponse, status_code=status.HTTP_201_CREATED)
def register_new_user(user_data: schemas.UserBase, db: Session = Depends(get_db)):
    """
    Registers an autonomous node/user into the network core directory.
    """
    existing_user = db.query(models.UserModel).filter(models.UserModel.user_id == user_data.user_id).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"User with identifier '{user_data.user_id}' already exists in the grid registry."
        )
    
    db_user = models.UserModel(
        user_id=user_data.user_id,
        role=user_data.role,
        role_status=user_data.role_status,
        user_donation_active_status=user_data.user_donation_active_status,
        inactive_trigger_comment=user_data.inactive_trigger_comment
    )
    
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    
    # Track registration event inside local telemetry file streams
    telemetry_stream.log_interaction_event(
        user_id=db_user.user_id,
        event_type="USER_REGISTRATION",
        status_payload={"role": db_user.role, "status": db_user.user_donation_active_status}
    )
    
    return db_user


@router.get("/{user_id}", response_model=schemas.UserResponse)
def get_user_by_id(user_id: str, db: Session = Depends(get_db)):
    """
    Retrieves full user node state from the database.
    """
    user = db.query(models.UserModel).filter(models.UserModel.user_id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User node '{user_id}' could not be located."
        )
    return user


@router.get("/{user_id}/medical-profile", response_model=schemas.MedicalProfileResponse)
def get_user_medical_profile(user_id: str, db: Session = Depends(get_db)):
    """
    Fetches geo-coordinates and health indicators for a specified user node.
    Automatically computes predictive willingness using the local sagemaker heuristics ranker.
    """
    profile = db.query(models.MedicalProfileModel).filter(models.MedicalProfileModel.user_id == user_id).first()
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Medical profile map for user '{user_id}' does not exist."
        )
    return profile


@router.put("/{user_id}/status")
def update_donation_active_status(
    user_id: str, 
    new_status: str, 
    comment: Optional[str] = None, 
    db: Session = Depends(get_db)
):
    """
    Dynamically modifies active status (e.g., 'Active', 'Temporarily Suspended', 'Inactive').
    Triggers an immediate telemetry event record downstream.
    """
    user = db.query(models.UserModel).filter(models.UserModel.user_id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User node '{user_id}' does not exist."
        )
    
    user.user_donation_active_status = new_status
    user.inactive_trigger_comment = comment
    db.commit()
    
    # Broadcast status change event to local log ecosystem
    telemetry_stream.log_interaction_event(
        user_id=user_id,
        event_type="DONATION_STATUS_CHANGE",
        status_payload={"new_status": new_status, "reason_comment": comment}
    )
    
    return {
        "status": "success",
        "message": f"User '{user_id}' donation grid access updated to '{new_status}' successfully."
    }