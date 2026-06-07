# # app/models.py
# import datetime
# from sqlalchemy import Column, String, Boolean, Float, Integer, Date, ForeignKey
# from sqlalchemy.orm import relationship
# from app.database import Base

# class UserModel(Base):
#     __tablename__ = "users"

#     user_id = Column(String, primary_key=True, index=True)
#     role = Column(String, nullable=True)
#     role_status = Column(Boolean, default=True)
#     user_donation_active_status = Column(String, default="Active")
#     inactive_trigger_comment = Column(String, nullable=True)

#     # Relationships
#     medical_profile = relationship("MedicalProfileModel", back_populates="user", uselist=False)


# class MedicalProfileModel(Base):
#     __tablename__ = "medical_profiles"

#     # Unique identifiers & relationships
#     profile_id = Column(String, primary_key=True, index=True)
#     user_id = Column(String, ForeignKey("users.user_id"), unique=True, index=True)
    
#     # Core Medical & GIS Properties
#     blood_group = Column(String, nullable=True)
#     gender = Column(String, nullable=True)
#     latitude = Column(Float, nullable=True)
#     longitude = Column(Float, nullable=True)
    
#     # Historical Lifecycle Analytics
#     donor_type = Column(String, default="First-time")  # "First-time" vs "Regular"
#     last_contacted_date = Column(Date, nullable=True)
#     last_donation_date = Column(Date, nullable=True)   # 💡 Deduplicated cleanly here
#     next_eligible_date = Column(Date, nullable=True)   # Core calendar metric
#     donations_till_date = Column(Float, default=0.0)
#     cycle_of_donations = Column(Integer, default=0)
    
#     # Performance & Engagement Ratios
#     total_calls = Column(Integer, default=0)
#     calls_to_donations_ratio = Column(Float, default=0.0)
#     eligibility_status = Column(String, default="eligible") # "eligible", "deferred"

#     # 🤖 WhatsApp AI Flow & Smart Dynamic Cooldown Flags
#     cooldown_until = Column(Date, nullable=True, default=datetime.date.today)
#     current_whatsapp_state = Column(String, default="IDLE")  # IDLE, WAITING_CONSENT, TRIAGE_Q1, TRIAGE_Q2

#     # Database Mapping Relationships
#     user = relationship("UserModel", back_populates="medical_profile")

# class BloodBridgeModel(Base):
#     __tablename__ = "blood_bridge_groups"

#     bridge_id = Column(String, primary_key=True, index=True)
#     patient_user_id = Column(String, nullable=True)
#     bridge_gender = Column(String, nullable=True)
#     bridge_blood_group = Column(String, nullable=True)
#     quantity_required = Column(Float, default=1.0)
#     last_transfusion_date = Column(Date, nullable=True)
#     expected_next_transfusion_date = Column(Date, nullable=True)
#     frequency_in_days = Column(Integer, default=21)
#     status_of_bridge = Column(Boolean, default=True)



# app/models.py
from sqlalchemy import Column, String, Float, Integer, Date, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base

class UserModel(Base):
    __tablename__ = "users"
    user_id = Column(String, primary_key=True, index=True)
    full_name = Column(String, nullable=False)
    role = Column(String, default="Donor")  # "Donor", "Patient", "Volunteer"
    user_donation_active_status = Column(String, default="Active") # "Active", "Inactive"
    
    medical_profile = relationship("MedicalProfileModel", uselist=False, back_populates="user")

class MedicalProfileModel(Base):
    __tablename__ = "medical_profiles"
    profile_id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String, ForeignKey("users.user_id"), unique=True)
    blood_group = Column(String, nullable=False)  # "O", "A", "B", "AB"
    rh_factor = Column(String, nullable=False)    # "+", "-"
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    eligibility_status = Column(String, default="eligible") # "eligible", "ineligible"
    cooldown_until = Column(Date, nullable=True)
    calls_to_donations_ratio = Column(Float, default=0.0)
    donor_type = Column(String, default="Regular") # "First-time", "Regular"
    
    user = relationship("UserModel", back_populates="medical_profile")

class TransfusionJobModel(Base):
    __tablename__ = "transfusion_jobs"
    job_id = Column(String, primary_key=True)
    patient_id = Column(String, ForeignKey("users.user_id"))
    donor_id = Column(String, ForeignKey("users.user_id"), nullable=True)
    volunteer_id = Column(String, ForeignKey("users.user_id"), nullable=True)
    status = Column(String, default="MATCHING")  # "MATCHING", "COLLECTING", "DELIVERING", "COMPLETED"
    creation_date = Column(Date, nullable=False)