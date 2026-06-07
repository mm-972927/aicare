from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func, case
from app.core.database import get_db
from app.models.base import BloodRequest, User, NotificationLog, BridgeRoster, Patient
from app.services.matching import reliability_score  

router = APIRouter()
 
 
@router.get("/dashboard")
def dashboard(db: Session = Depends(get_db)):
    """Live operational stats for admin dashboard."""
 
    # Request counts
    req_stats = db.query(
        func.count(BloodRequest.id).label("total"),
        func.sum(case((BloodRequest.status == "open", 1), else_=0)).label("active"),
        func.sum(case((BloodRequest.status == "escalated", 1), else_=0)).label("critical"),
        func.sum(case((BloodRequest.is_emergency == True, 1), else_=0)).label("emergency"),
        func.sum(case((BloodRequest.status == "fulfilled", 1), else_=0)).label("fulfilled"),
    ).first()
 
    # Donor stats
    donor_stats = db.query(
        func.count(User.id).label("total_donors"),
        func.sum(case((User.user_donation_active_status == "Active", 1), else_=0)).label("active_donors"),
        func.sum(case((User.eligibility_status == "eligible", 1), else_=0)).label("eligible_now"),
    ).first()
 
    # Notification funnel (last 30 days)
    notif = db.query(
        func.count(NotificationLog.id).label("sent"),
        func.sum(case((NotificationLog.response == "YES", 1), else_=0)).label("confirmed"),
        func.sum(case((NotificationLog.response == "NO", 1), else_=0)).label("declined"),
    ).first()
 
    # Recent critical requests
    critical = (
        db.query(BloodRequest)
        .filter(BloodRequest.status == "escalated")
        .order_by(BloodRequest.created_at.desc())
        .limit(10)
        .all()
    )
 
    return {
        "requests": {
            "total": req_stats.total or 0,
            "active": req_stats.active or 0,
            "critical": req_stats.critical or 0,
            "emergency": req_stats.emergency or 0,
            "fulfilled": req_stats.fulfilled or 0,
        },
        "donors": {
            "total": donor_stats.total_donors or 0,
            "active": donor_stats.active_donors or 0,
            "eligible_now": donor_stats.eligible_now or 0,
        },
        "notifications": {
            "sent": notif.sent or 0,
            "confirmed": notif.confirmed or 0,
            "declined": notif.declined or 0,
            "response_rate": round((notif.confirmed or 0) / max(notif.sent or 1, 1) * 100, 1),
        },
        "critical_cases": critical,
    }
 
 
@router.get("/blood-group-stats")
def blood_group_stats(db: Session = Depends(get_db)):
    """Eligible donor count by blood group."""
    rows = (
        db.query(User.blood_group, func.count(User.id).label("count"))
        .filter(User.eligibility_status == "eligible", User.user_donation_active_status == "Active")
        .group_by(User.blood_group)
        .all()
    )
    return [{"blood_group": r.blood_group, "eligible_donors": r.count} for r in rows]
 
 
@router.get("/donor-intelligence")
def donor_intelligence(db: Session = Depends(get_db)):
    """Top and bottom donors by reliability."""
    donors = db.query(User).filter(User.user_donation_active_status == "Active").all()
    
    data = []
    for d in donors:
        data.append({
            "id": d.id,
            "name": d.name,
            "blood_group": d.blood_group,
            "calls_to_donations_ratio": d.calls_to_donations_ratio,
            "donations_till_date": d.donations_till_date,
            "reliability_score": d.reliability_score,
            "eligibility_status": d.eligibility_status,
            "active_status": d.user_donation_active_status,
        })
 
    data.sort(key=lambda x: x["reliability_score"] or 0, reverse=True)
    return {"top": data[:20], "flagged": [d for d in data if (d["calls_to_donations_ratio"] or 0) > 10]}
 
 
@router.post("/escalate/{request_id}")
def escalate(request_id: int, db: Session = Depends(get_db)):
    req = db.query(BloodRequest).get(request_id)
    if req:
        req.status = "escalated"
        req.escalated_to_admin = True
        db.commit()
    return {"escalated": True, "request_id": request_id}