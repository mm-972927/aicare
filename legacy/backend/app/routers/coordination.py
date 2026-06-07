# # app/routers/coordination.py
# import math
# from datetime import date
# from fastapi import APIRouter, Depends, HTTPException, status
# from sqlalchemy.orm import Session
# from app.database import get_db
# from app import models, schemas
# # from app.aws.sagemaker_rank import sagemaker_ranker
# # from app.aws.kinesis_stream import telemetry_stream
# from app.local.sagemaker_rank import sagemaker_ranker
# from app.local.kinesis_stream import telemetry_stream

# router = APIRouter(prefix="/api/v1/coordinate", tags=["Care Coordination & Orchestration Layer"])

# def calculate_haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
#     """
#     Calculates the great-circle distance between two points on the 
#     Earth's surface using latitudes and longitudes in degrees.
#     """
#     if lat1 is None or lon1 is None or lat2 is None or lon2 is None:
#         return 9999.0 # Large default fallback value if coordinates are unmapped
        
#     R = 6371.0 # Earth's radius constant in kilometers
    
#     rad_lat1 = math.radians(lat1)
#     rad_lon1 = math.radians(lon1)
#     rad_lat2 = math.radians(lat2)
#     rad_lon2 = math.radians(lon2)
    
#     dlat = rad_lat2 - rad_lat1
#     dlon = rad_lon2 - rad_lon1
    
#     a = math.sin(dlat / 2)**2 + math.cos(rad_lat1) * math.cos(rad_lat2) * math.sin(dlon / 2)**2
#     c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    
#     return R * c

# @router.post("/orchestrate-matching-pool", response_model=list[schemas.DonorMatchResponse])
# def orchestrate_matching_pool(payload: schemas.MatchingRequest, db: Session = Depends(get_db)):
#     """
#     Combines localized spatial calculations with conversion probability scores 
#     to output a prioritized donor pool for automated notifications.
#     """
#     # 1. Query available candidate rows matching blood parameters using indexes
#     candidate_profiles = db.query(models.MedicalProfileModel).join(
#         models.UserModel, models.MedicalProfileModel.user_id == models.UserModel.user_id
#     ).filter(
#         models.MedicalProfileModel.blood_group == payload.target_blood_group,
#         models.UserModel.user_donation_active_status == "Active",
#         models.MedicalProfileModel.eligibility_status == "eligible"
#     ).all()
    
#     scored_pool = []
    
#     for item in candidate_profiles:
#         # Calculate geographic Haversine distance
#         distance = calculate_haversine_distance(
#             payload.latitude, payload.longitude, 
#             item.latitude, item.longitude
#         )
        
#         # Enforce maximum distance boundaries for standard paths unless it is an emergency
#         if distance > 40.0 and not payload.is_emergency:
#             continue
            
#         # 2. Extract priority score (uses a math formula locally or invokes an active SageMaker endpoint)
#         willingness_probability = sagemaker_ranker.score_donor_conversion_probability(
#             distance_km=distance,
#             calls_to_donations_ratio=float(item.calls_to_donations_ratio or 0.0),
#             donor_type=item.donor_type
#         )
        
#         scored_pool.append({
#             "user_id": item.user_id,
#             "blood_group": item.blood_group,
#             "donor_type": item.donor_type,
#             "distance_km": round(distance, 2),
#             "eligibility_status": item.eligibility_status,
#             "calls_to_donations_ratio": float(item.calls_to_donations_ratio or 0.0),
#             "priority_score": round(willingness_probability * 100, 2)
#         })
        
#     # Sort data: Highest calculated priority metrics bubble up to the top
#     scored_pool.sort(key=lambda x: x["priority_score"], reverse=True)
#     return scored_pool[:8]

# @router.post("/process-webhook-response")
# def handle_incoming_donor_reply(user_id: str, decision_token: str, bridge_id: str, db: Session = Depends(get_db)):
#     """
#     Receives incoming webhook text payloads, updates interaction metrics, 
#     recalculates response fatigue ratios, and logs data streams into Kinesis.
#     """
#     profile = db.query(models.MedicalProfileModel).filter(models.MedicalProfileModel.user_id == user_id).first()
#     if not profile:
#         raise HTTPException(status_code=404, detail="Target tracking profile not found.")
        
#     profile.total_calls += 1
    
#     if decision_token.upper() == "ACCEPT":
#         event_status = "Donor_Confirmed_Slot"
#         profile.last_contacted_date = date.today()
#         profile.donations_till_date = float(profile.donations_till_date or 0.0) + 1.0
#     else:
#         event_status = "Donor_Declined_Escalation_Triggered"
        
#     # Recalculate calls-to-donations fatigue parameters to refine future matching selections
#     profile.calls_to_donations_ratio = float(profile.total_calls) / max(1.0, float(profile.donations_till_date or 1.0))
#     db.commit()
    
#     # Stream telemetry parameters directly (into a local JSON log file or an active AWS Kinesis shard)
#     telemetry_stream.log_interaction_event(
#         user_id=user_id,
#         event_type=event_status,
#         status_payload={"bridge_id": bridge_id, "ratio_metric": profile.calls_to_donations_ratio}
#     )
    
#     return {"status": "processed", "action_node": event_status}

# _________________________________________________________________________________________________________________________
# # app/routers/coordination.py
# import math
# from fastapi import APIRouter, Depends, HTTPException, status
# from sqlalchemy.orm import Session
# from typing import List
# from app.database import SessionLocal
# from app import models, schemas
# from app.local.sagemaker_rank import sagemaker_ranker  # Uses your offline math layout

# router = APIRouter(
#     prefix="/coordination",
#     tags=["Care Coordination Engine"]
# )

# def get_db():
#     db = SessionLocal()
#     try:
#         yield db
#     finally:
#         db.close()

# def haversine_distance(lat1, lon1, lat2, lon2):
#     """Calculates kilometer vectors between coordinate sets offline."""
#     if None in (lat1, lon1, lat2, lon2):
#         return 999.0
#     R = 6371.0  # Earth's radius in kilometers
#     d_lat = math.radians(lat2 - lat1)
#     d_lon = math.radians(lon2 - lon1)
#     a = (math.sin(d_lat / 2) ** 2 + 
#          math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(d_lon / 2) ** 2)
#     c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
#     return R * c

# @router.post("/match", response_model=List[schemas.DonorMatchResponse])
# def discover_matching_donors(request: schemas.MatchingRequest, db: Session = Depends(get_db)):
#     """
#     Evaluates, scores, and filters candidate donors within distance vectors.
#     """
#     # Query potential candidates matching the target blood type
#     candidates = db.query(models.MedicalProfileModel, models.UserModel).\
#         join(models.UserModel, models.MedicalProfileModel.user_id == models.UserModel.user_id).\
#         filter(models.MedicalProfileModel.blood_group == request.target_blood_group).\
#         filter(models.UserModel.user_donation_active_status == "Active").all()
        
#     results = []
#     max_distance_limit = 50.0 if not request.is_emergency else 9999.0

#     for profile, user in candidates:
#         distance = haversine_distance(request.latitude, request.longitude, profile.latitude, profile.longitude)
        
#         # Filter away donors outside physical containment bounds if not an emergency route
#         if distance > max_distance_limit:
#             continue
            
#         # Invoke local deterministic mathematical formula to score probability
#         raw_prob = sagemaker_ranker.score_donor_conversion_probability(
#             distance_km=distance,
#             calls_to_donations_ratio=profile.calls_to_donations_ratio,
#             donor_type=profile.donor_type
#         )
        
#         priority_score = raw_prob * 100.0  # Scale up to a percentage representation
        
#         results.append({
#             "user_id": user.user_id,
#             "blood_group": profile.blood_group,
#             "donor_type": profile.donor_type,
#             "distance_km": distance,
#             "eligibility_status": profile.eligibility_status,
#             "calls_to_donations_ratio": profile.calls_to_donations_ratio,
#             "priority_score": priority_score
#         })
        
#     # Sort matching array by highest priority conversion match score
#     results.sort(key=lambda x: x["priority_score"], reverse=True)
#     return results


# app/routers/coordination.py
import datetime
import math
import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.database import SessionLocal
from app import models, schemas

router = APIRouter(prefix="/coordination", tags=["Coordination Engine"])

def get_db():
    db = SessionLocal()
    try: yield db
    finally: db.close()

def check_blood_compatibility(d_group, d_rh, p_group, p_rh):
    # Standard medical matrix for packed red blood cells
    if d_rh == "+" and p_rh == "-":
        return False
    if d_group == "O": return True
    if d_group == p_group: return True
    if p_group == "AB": return True
    return False

def calculate_haversine(lat1, lon1, lat2, lon2):
    if None in [lat1, lon1, lat2, lon2]: return 999.0
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1))*math.cos(math.radians(lat2))*math.sin(dlon/2)**2
    return round(2 * R * math.atan2(math.sqrt(a), math.sqrt(1-a)), 2)

def score_and_rank(candidates, t_bg, t_rh, t_lat, t_lon):
    scored = []
    for p in candidates:
        if not p.user or p.user.user_donation_active_status != "Active":
            continue
        if not check_blood_compatibility(p.blood_group, p.rh_factor, t_bg, t_rh):
            continue
            
        dist = calculate_haversine(p.latitude, p.longitude, t_lat, t_lon)
        ratio = p.calls_to_donations_ratio or 0.0
        
        # Reliability & priority metrics formulation
        reliability_score = round((1.0 - min(ratio, 0.8)) * 100, 2)
        priority_score = (reliability_score * 0.6) + (max(0, (50.0 - dist)) / 50.0 * 40.0)
        
        if p.donor_type == "First-time":
            priority_score += 15.0  # Donor engagement motivation modifier
            
        scored.append({
            "user_id": p.user_id,
            "full_name": p.user.full_name,
            "blood_group": f"{p.blood_group}{p.rh_factor}",
            "distance_km": dist,
            "reliability_score": reliability_score,
            "priority_score": min(round(priority_score, 2), 100.0)
        })
    return sorted(scored, key=lambda x: x["priority_score"], reverse=True)

# 🌐 Form Workflow: Public Requests (Unlimited Pool Size)
@router.post("/match-public")
def public_match(req: schemas.PublicMatchRequest, db: Session = Depends(get_db)):
    today = datetime.date.today()
    candidates = db.query(models.MedicalProfileModel).filter(
        models.MedicalProfileModel.eligibility_status == "eligible",
        (models.MedicalProfileModel.cooldown_until == None) | (models.MedicalProfileModel.cooldown_until <= today)
    ).all()
    return score_and_rank(candidates, req.blood_group, req.rh_factor, req.latitude, req.longitude)

# 📋 Finder Workflow: Registered Patients (Strictly 8-10 Matches Pool Size)
@router.post("/match-patient/{patient_id}")
def patient_match(patient_id: str, db: Session = Depends(get_db)):
    today = datetime.date.today()
    p_profile = db.query(models.MedicalProfileModel).filter(models.MedicalProfileModel.user_id == patient_id).first()
    if not p_profile:
        raise HTTPException(status_code=404, detail="Patient profile missing")
        
    candidates = db.query(models.MedicalProfileModel).filter(
        models.MedicalProfileModel.user_id != patient_id,
        models.MedicalProfileModel.eligibility_status == "eligible",
        (models.MedicalProfileModel.cooldown_until == None) | (models.MedicalProfileModel.cooldown_until <= today)
    ).all()
    
    full_pool = score_and_rank(candidates, p_profile.blood_group, p_profile.rh_factor, p_profile.latitude, p_profile.longitude)
    return full_pool[:10]  # Enforce structural limit of 8-10 elements

# 🚴 Volunteer Logistics Delivery Chain Workflow
@router.post("/assign-chain")
def assign_delivery_chain(patient_id: str, donor_id: str, db: Session = Depends(get_db)):
    p_profile = db.query(models.MedicalProfileModel).filter(models.MedicalProfileModel.user_id == patient_id).first()
    if not p_profile: raise HTTPException(status_code=404, detail="Patient node not found")
    
    # Locate closest active volunteer to secure the lifecycle path
    volunteers = db.query(models.UserModel).filter(models.UserModel.role == "Volunteer", models.UserModel.user_donation_active_status == "Active").all()
    best_vol, min_d = None, float('inf')
    
    for v in volunteers:
        v_prof = db.query(models.MedicalProfileModel).filter(models.MedicalProfileModel.user_id == v.user_id).first()
        if v_prof:
            d = calculate_haversine(v_prof.latitude, v_prof.longitude, p_profile.latitude, p_profile.longitude)
            if d < min_d: min_d, best_vol = d, v.user_id
            
    job = models.TransfusionJobModel(
        job_id=str(uuid.uuid4())[:8], patient_id=patient_id, donor_id=donor_id,
        volunteer_id=best_vol, status="COLLECTING", creation_date=datetime.date.today()
    )
    db.add(job)
    db.commit()
    return {"status": "Chain Initiated", "job_id": job.job_id, "assigned_volunteer": best_vol}