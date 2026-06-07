# app/routers/whatsapp.py
import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app import models, schemas

router = APIRouter(prefix="/webhook", tags=["WhatsApp AI Conversational Webhook Gateway"])

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.post("/whatsapp-inbound")
def process_conversational_triage(payload: schemas.WhatsAppWebhookPayload, db: Session = Depends(get_db)):
    profile = db.query(models.MedicalProfileModel).filter(models.MedicalProfileModel.user_id == payload.donor_id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Donor phone tracking anchor missing")
        
    intent = payload.incoming_text.strip().lower()
    today = datetime.date.today()
    
    # STATE 1: Awaiting Initial Engagement Consent
    if profile.current_whatsapp_state == "WAITING_CONSENT":
        if any(word in intent for word in ["yes", "ok", "sure", "donate", "agree"]):
            profile.current_whatsapp_state = "TRIAGE_Q1"
            db.commit()
            return {
                "response_text": "Thank you for consenting! 🩸 Question 1/3: Have you had any alcohol or antibiotics in the past 48 hours? (Reply Yes/No)"
            }
        elif any(word in intent for word in ["no", "busy", "unavailable", "cannot", "next time"]):
            # 💡 POLICY: Explicitly Unavailable -> Set strict 2-week ($14\text{ days}$) cooldown lock
            profile.cooldown_until = today + datetime.timedelta(days=14)
            profile.current_whatsapp_state = "IDLE"
            db.commit()
            return {
                "response_text": "Understood completely. We have updated the network matrix to pause contacts for 2 weeks. Thank you!"
            }
            
    # STATE 2: Medical Question 1 Triage Check
    elif profile.current_whatsapp_state == "TRIAGE_Q1":
        if "no" in intent:
            profile.current_whatsapp_state = "TRIAGE_Q2"
            db.commit()
            return {
                "response_text": "Perfect. Question 2/3: Have you traveled or received vaccines within the last 30 days? (Reply Yes/No)"
            }
        else:
            # Failed safety check -> Fallback to temporary 2-week hold
            profile.cooldown_until = today + datetime.timedelta(days=14)
            profile.current_whatsapp_state = "IDLE"
            db.commit()
            return {"response_text": "Under safety guidelines, we will pause matching for 2 weeks. Stay healthy!"}

    # STATE 3: Final Triage & Full Donation Completion Logging
    elif profile.current_whatsapp_state == "TRIAGE_Q2":
        if "no" in intent:
            # 💡 DONATION SUCCESS POLICY: Lock profile from messaging for exactly 3 months 15 days ($105\text{ days}$)
            profile.last_donation_date = today
            profile.cooldown_until = today + datetime.timedelta(days=105)
            profile.current_whatsapp_state = "IDLE"
            profile.donor_type = "Regular"  # Transition from First-time to regular donor status
            profile.cycle_of_donations += 1
            db.commit()
            return {
                "response_text": "Awesome! Triage complete. Your operational token has been matched to the hospital bed. Cooldown period of 3 Months and 15 Days has been locked."
            }
            
    # 💡 FALLBACK POLICY: If text is unresponsive, ambiguous, or ignored -> apply standard 2-week cooldown baseline
    profile.cooldown_until = today + datetime.timedelta(days=14)
    profile.current_whatsapp_state = "IDLE"
    db.commit()
    return {"response_text": "Session timeout or unexpected parameter. Applying defensive 2-week normal grid protection hold."}