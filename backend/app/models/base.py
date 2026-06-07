from sqlalchemy import (Column, String, Integer, Float, Boolean, DateTime,
                        Text, ForeignKey, Enum as SAEnum)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base
import enum
 
 
class RoleEnum(str, enum.Enum):
    bridge_donor = "Bridge Donor"
    emergency_donor = "Emergency Donor"
    volunteer = "Volunteer"
 
 
class User(Base):
    __tablename__ = "users"
 
    id = Column(String, primary_key=True)          # hashed user_id from dataset
    name = Column(String, nullable=True)
    phone = Column(String, nullable=True)
    gender = Column(String)
    blood_group = Column(String, nullable=False)
    latitude = Column(Float)
    longitude = Column(Float)
    role = Column(String)
    donor_type = Column(String)
    registration_date = Column(DateTime)
    status = Column(String, default="active")
    user_donation_active_status = Column(String, default="Active")
 
    # Donation history
    total_calls = Column(Integer, default=0)
    donations_till_date = Column(Integer, default=0)
    calls_to_donations_ratio = Column(Float, default=0.0)
    last_contacted_date = Column(DateTime, nullable=True)
    last_donation_date = Column(DateTime, nullable=True)
    next_eligible_date = Column(DateTime, nullable=True)
    cycle_of_donations = Column(Integer, default=90)
    eligibility_status = Column(String, default="eligible")
    inactive_trigger_comment = Column(Text, nullable=True)
 
    # Reliability score (computed)
    reliability_score = Column(Float, default=50.0)
 
    created_at = Column(DateTime, server_default=func.now())
 
    bridge_slots = relationship("BridgeRoster", back_populates="donor", foreign_keys="BridgeRoster.donor_id")
 
 
class Patient(Base):
    __tablename__ = "patients"
 
    id = Column(String, primary_key=True)          # hashed bridge_id
    blood_group = Column(String, nullable=False)
    gender = Column(String)
    quantity_required = Column(Integer, default=1)
    frequency_in_days = Column(Integer, default=21)
    last_transfusion_date = Column(DateTime, nullable=True)
    expected_next_transfusion_date = Column(DateTime, nullable=True)
    bridge_status = Column(Boolean, default=True)
    latitude = Column(Float)
    longitude = Column(Float)
    created_at = Column(DateTime, server_default=func.now())
 
    bridge_rosters = relationship("BridgeRoster", back_populates="patient")
 
 
class BridgeRoster(Base):
    """Maps donors to a patient for a 4-month cycle."""
    __tablename__ = "bridge_rosters"
 
    id = Column(Integer, primary_key=True, autoincrement=True)
    patient_id = Column(String, ForeignKey("patients.id"), nullable=False)
    donor_id = Column(String, ForeignKey("users.id"), nullable=False)
    priority_rank = Column(Integer)
    score = Column(Float)
    consent_status = Column(String, default="pending")   # pending/yes/no/later
    cycle_start = Column(DateTime)
    cycle_end = Column(DateTime)
    created_at = Column(DateTime, server_default=func.now())
 
    patient = relationship("Patient", back_populates="bridge_rosters")
    donor = relationship("User", back_populates="bridge_slots", foreign_keys=[donor_id])
 
 
class BloodRequest(Base):
    __tablename__ = "blood_requests"
 
    id = Column(Integer, primary_key=True, autoincrement=True)
    patient_id = Column(String, ForeignKey("patients.id"), nullable=True)
    blood_group = Column(String, nullable=False)
    hospital = Column(String)
    location = Column(String)
    latitude = Column(Float)
    longitude = Column(Float)
    units_required = Column(Integer, default=1)
    is_emergency = Column(Boolean, default=False)
    date_needed = Column(DateTime)
    status = Column(String, default="open")    # open/matched/fulfilled/escalated
    escalated_to_admin = Column(Boolean, default=False)
    created_at = Column(DateTime, server_default=func.now())
 
 
class NotificationLog(Base):
    __tablename__ = "notification_logs"
 
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String, ForeignKey("users.id"))
    request_id = Column(Integer, ForeignKey("blood_requests.id"), nullable=True)
    template = Column(String)           # soft / urgent
    message = Column(Text)
    sent_at = Column(DateTime, server_default=func.now())
    response = Column(String, nullable=True)    # YES/NO/LATER/CALL ME
    responded_at = Column(DateTime, nullable=True)
    sns_message_id = Column(String, nullable=True)