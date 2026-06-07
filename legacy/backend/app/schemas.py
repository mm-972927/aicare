# app/schemas.py
from pydantic import BaseModel, Field
from typing import Optional, Dict, List
from datetime import date

# ==========================================
# 1. CORE ENTITY SCHEMAS (Base Data Objects)
# ==========================================

class UserBase(BaseModel):
    user_id: str
    role: Optional[str] = None
    role_status: bool = True
    user_donation_active_status: str = "Active"
    inactive_trigger_comment: Optional[str] = None

class UserResponse(UserBase):
    class Config:
        from_attributes = True  # Allows Pydantic to read SQLAlchemy models directly


class MedicalProfileBase(BaseModel):
    profile_id: str
    user_id: str
    blood_group: Optional[str] = None
    gender: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    donor_type: str = "Other"
    last_contacted_date: Optional[date] = None
    last_donation_date: Optional[date] = None
    next_eligible_date: Optional[date] = None
    donations_till_date: float = 0.0
    eligibility_status: str = "eligible"
    cycle_of_donations: int = 0
    total_calls: int = 0
    calls_to_donations_ratio: float = 0.0

class MedicalProfileResponse(MedicalProfileBase):
    class Config:
        from_attributes = True


class BloodBridgeBase(BaseModel):
    bridge_id: str
    patient_user_id: Optional[str] = None
    bridge_gender: Optional[str] = None
    bridge_blood_group: Optional[str] = "Unknown"
    quantity_required: float = 1.0
    last_transfusion_date: Optional[date] = None
    expected_next_transfusion_date: Optional[date] = None
    frequency_in_days: int = 21
    status_of_bridge: bool = True

class BloodBridgeResponse(BloodBridgeBase):
    class Config:
        from_attributes = True


# ==========================================
# 2. COORDINATION LAYER SCHEMAS (Matching)
# ==========================================

class MatchingRequest(BaseModel):
    """
    Request model sent to the matching pool endpoint to discover
    the best matching prioritized donors within proximity boundaries.
    """
    patient_id: str = Field(..., description="The unique user identifier of the recipient/bridge patient")
    target_blood_group: str = Field(..., description="Target blood type required (e.g., 'O Positive', 'A Negative')")
    latitude: float = Field(..., description="Patient or distribution hub latitude coordinate")
    longitude: float = Field(..., description="Patient or distribution hub longitude coordinate")
    is_emergency: bool = Field(False, description="Toggles emergency state to lift maximum distance caps")


class DonorMatchResponse(BaseModel):
    """
    Response contract representing an evaluated candidate donor, ordered
    by proximity distance vectors and predictive willingness scores.
    """
    user_id: str
    blood_group: str
    donor_type: str
    distance_km: float
    eligibility_status: str
    calls_to_donations_ratio: float
    priority_score: float = Field(..., description="Composite priority index scaled between 0.00 and 100.00")

    class Config:
        from_attributes = True


# ==========================================
# 3. ANALYTICS ENGINE SCHEMAS (Dashboard)
# ==========================================

# class DashboardMetricsResponse(BaseModel):
#     """
#     Consolidated response tracking the operational metrics of the blood bank grid.
#     """
#     total_users: int = Field(..., description="Total unique user entries indexed")
#     active_donors: int = Field(..., description="Count of users with an active donation registry tag")
#     eligible_donors: int = Field(..., description="Count of healthy, eligible donors who cleared cycle intervals")
#     active_blood_bridges: int = Field(..., description="Number of running active blood transfusion bridges")
#     blood_group_distribution: Dict[str, int] = Field(
#         ..., 
#         description="Key-value mapping tracking specific counts per blood group cluster"
#     )

#     class Config:
#         from_attributes = True


class DashboardMetricsResponse(BaseModel):
    """
    Expanded operational metrics for the Blood Warriors network grid.
    """
    total_users: int
    active_donors: int
    eligible_donors: int
    active_blood_bridges: int
    
    # New metrics
    total_patients: int = Field(..., description="Total unique patient profiles tracked")
    active_emergencies: int = Field(..., description="Current live unfulfilled emergency loops")
    churned_donors: int = Field(..., description="Registered donors with zero conversion after multiple engagements")
    critical_groups: List[str] = Field(..., description="Blood groups experiencing critical donor shortages")
    
    blood_group_distribution: Dict[str, int]

    class Config:
        from_attributes = True

class MatchingRequest(BaseModel):
    target_blood_group: str = Field(..., example="O+")
    latitude: float = Field(..., example=17.385044)
    longitude: float = Field(..., example=78.486671)

class PatientMatchingRequest(BaseModel):
    patient_id: str = Field(..., description="Unique ID of the registered patient row")

class DonorMatchResponse(BaseModel):
    user_id: str
    blood_group: str
    distance_km: float
    priority_score: float
    whatsapp_status: str

class WhatsAppWebhookPayload(BaseModel):
    donor_id: str
    incoming_text: str