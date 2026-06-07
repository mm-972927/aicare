"""
Donor Matching Engine
Scores donors using: blood compatibility, distance, reliability, eligibility, willingness.
"""
from datetime import datetime, timezone
from math import radians, cos, sin, asin, sqrt
from sqlalchemy.orm import Session
from app.models.base import User, BridgeRoster, NotificationLog
from app.core.config import (COMPATIBILITY, DEFAULT_RADIUS_KM, RARE_RADIUS_KM,
                              RARE_BLOOD_GROUPS, MIN_DONATION_GAP_DAYS, DONORS_PER_BRIDGE)
 
 
def haversine_km(lat1, lon1, lat2, lon2) -> float:
    R = 6371
    lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
    dlat, dlon = lat2 - lat1, lon2 - lon1
    a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
    return 2 * R * asin(sqrt(a))
 
 
def distance_score(km: float, max_km: float) -> float:
    """Returns 0–100; closer = higher."""
    return max(0.0, 100.0 * (1 - km / max_km))
 
 
def reliability_score(donor: User, db: Session) -> float:
    """
    Reliability Score =
      40% response history (inverse calls_to_donations_ratio)
      20% successful donations (capped at 20 donations)
      15% availability (eligibility_status)
      15% recent willingness (last YES within 14 days)
      10% response speed (last_contacted → last_donation gap)
    """
    now = datetime.now(timezone.utc)
 
    # 40% — response history (lower ratio = better)
    ratio = donor.calls_to_donations_ratio or 0
    if ratio == 0 and donor.donations_till_date and donor.donations_till_date > 0:
        ratio = 1.0  # treat as perfect if donated without tracked calls
    resp_score = 100.0 / (1 + ratio) if ratio >= 0 else 50.0
 
    # 20% — donation count (cap at 20)
    don_score = min(100.0, (donor.donations_till_date or 0) * 5)
 
    # 15% — eligibility
    avail_score = 100.0 if donor.eligibility_status == "eligible" else 0.0
 
    # 15% — recent willingness (check last notification response)
    will_score = 50.0
    last_notif = (
        db.query(NotificationLog)
        .filter(NotificationLog.user_id == donor.id, NotificationLog.response != None)
        .order_by(NotificationLog.responded_at.desc())
        .first()
    )
    if last_notif and last_notif.responded_at:
        responded_at = last_notif.responded_at
        if responded_at.tzinfo is None:
            responded_at = responded_at.replace(tzinfo=timezone.utc)
        days_ago = (now - responded_at).days
        if last_notif.response == "YES":
            will_score = 100.0 if days_ago <= 14 else 75.0
        elif last_notif.response == "NO":
            will_score = 10.0
        elif last_notif.response == "LATER":
            will_score = 40.0
 
    # 10% — response speed (if last_donation and last_contacted both exist)
    speed_score = 50.0
    if donor.last_contacted_date and donor.last_donation_date:
        contacted = donor.last_contacted_date
        donated = donor.last_donation_date
        if contacted.tzinfo is None:
            contacted = contacted.replace(tzinfo=timezone.utc)
        if donated.tzinfo is None:
            donated = donated.replace(tzinfo=timezone.utc)
        gap_days = max(0, (donated - contacted).days)
        speed_score = max(0.0, 100.0 - gap_days * 3)  # penalise slow response
 
    return (0.40 * resp_score + 0.20 * don_score +
            0.15 * avail_score + 0.15 * will_score + 0.10 * speed_score)
 
 
def find_donors(
    db: Session,
    blood_group: str,
    lat: float,
    lon: float,
    limit: int = DONORS_PER_BRIDGE,
    is_emergency: bool = False,
) -> list[dict]:
    """Return top N scored donors for a given blood group and location."""
    compatible = COMPATIBILITY.get(blood_group, [blood_group])
    max_km = RARE_RADIUS_KM if blood_group in RARE_BLOOD_GROUPS else DEFAULT_RADIUS_KM
    if is_emergency:
        max_km = max_km * 2   # expand radius for emergencies
 
    candidates = (
        db.query(User)
        .filter(
            User.blood_group.in_(compatible),
            User.status == "active",
        )
        .all()
    )
 
    scored = []
    for donor in candidates:
        # Skip if not eligible (unless emergency)
        if not is_emergency and donor.eligibility_status != "eligible":
            continue
        # Skip inactive donors flagged by system
        if donor.user_donation_active_status == "Inactive" and not is_emergency:
            continue
 
        if donor.latitude is None or donor.longitude is None:
            continue
 
        km = haversine_km(lat, lon, donor.latitude, donor.longitude)
        if km > max_km:
            continue
 
        rel = reliability_score(donor, db)
        dist = distance_score(km, max_km)
 
        # Final composite score
        final = 0.40 * rel + 0.40 * dist + 0.20 * (100.0 if donor.eligibility_status == "eligible" else 0)
 
        scored.append({
            "donor_id": donor.id,
            "name": donor.name,
            "blood_group": donor.blood_group,
            "distance_km": round(km, 2),
            "reliability_score": round(rel, 1),
            "final_score": round(final, 1),
            "eligibility_status": donor.eligibility_status,
            "phone": donor.phone,
        })
 
    scored.sort(key=lambda x: x["final_score"], reverse=True)
    return scored[:limit]


def calculate_donor_risk_factor(donor: User, patient_blood_group: str, distance_km: float, max_radius_km: float) -> float:
    """
    Calculates operational Risk Factor percentage (0% to 100%).
    Higher value means higher deployment risk.
    """
    if max_radius_km <= 0:
        max_radius_km = 20.0

    # 1. Distance Risk Component (35% Weight)
    distance_risk = (distance_km / max_radius_km) * 100.0
    if distance_risk > 100.0:
        distance_risk = 100.0

    # 2. Response History Risk Component (35% Weight)
    # Higher ratio of unanswered calls = higher history risk
    ratio = getattr(donor, "calls_to_donations_ratio", 0.0) or 0.0
    response_risk = (ratio / 5.0) * 100.0
    if response_risk > 100.0:
        response_risk = 100.0

    # 3. Scarcity & Blood Match Risk Component (30% Weight)
    scarcity_risk = 0.0
    is_patient_rare = patient_blood_group in RARE_BLOOD_GROUPS
    is_donor_rare = donor.blood_group in RARE_BLOOD_GROUPS

    if is_patient_rare:
        if donor.blood_group != patient_blood_group:
            # Using precious O- universal backup instead of exact rare match
            if donor.blood_group == "O Negative":
                scarcity_risk = 80.0
            else:
                scarcity_risk = 50.0
        else:
            scarcity_risk = 0.0  # Perfect rare match conservation
    else:
        # Patient is common, but we are draining a rare donor's reserve pool!
        if is_donor_rare:
            scarcity_risk = 100.0
        else:
            scarcity_risk = 0.0

    # Composite Risk Weighted Sum
    final_risk = (distance_risk * 0.35) + (response_risk * 0.35) + (scarcity_risk * 0.30)
    
    # Return rounded bounded risk percentage
    return round(max(0.0, min(100.0, final_risk)), 1)