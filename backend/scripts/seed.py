"""
seed.py — Load Dataset.csv into bloodwarriors DB.
Run: python scripts/seed.py --csv path/to/Dataset.csv
"""
import argparse, hashlib, sys
from datetime import datetime, timezone
import pandas as pd
from sqlalchemy.orm import Session

sys.path.insert(0, ".")
from app.core.database import engine, SessionLocal
from app.models.base import Base, User, Patient, BridgeRoster

BLOOD_NORM = {
    "A Positive": "A Positive", "A Negative": "A Negative",
    "B Positive": "B Positive", "B Negative": "B Negative",
    "O Positive": "O Positive", "O Negative": "O Negative",
    "AB Positive": "AB Positive", "AB Negative": "AB Negative",
}

def parse_dt(val):
    if pd.isna(val) or val == "":
        return None
    for fmt in ("%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(str(val).strip(), fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return None

def clean_id(val):
    """Strip leading \\x and whitespace from hashed IDs."""
    if pd.isna(val):
        return None
    s = str(val).strip()
    return s.lstrip("\\x") if s.startswith("\\x") else s

def seed(csv_path: str):
    Base.metadata.create_all(bind=engine)
    df = pd.read_csv(csv_path, dtype=str).fillna("")
    print(f"Loaded {len(df)} rows from {csv_path}")

    db: Session = SessionLocal()
    users_added = patients_added = rosters_added = skipped = 0

    seen_patients = set()
    seen_users = set()

    for _, row in df.iterrows():
        uid = clean_id(row.get("user_id"))
        if not uid:
            skipped += 1
            continue

        # Clamp bad cycle values (up to 1958 in dataset)
        cycle = None
        try:
            c = int(float(row.get("cycle_of_donations") or 90))
            cycle = min(c, 365) if c > 0 else 90
        except (ValueError, TypeError):
            cycle = 90

        ratio = None
        try:
            ratio = float(row.get("calls_to_donations_ratio") or 0)
        except (ValueError, TypeError):
            ratio = 0.0

        # Upsert donor/user
        # if not db.query(User).get(uid):
        if uid not in seen_users:
            seen_users.add(uid)

            exists = db.query(User).filter(User.id == uid).first()

            if not exists:
                u = User(
                    id=uid,
                    gender=row.get("gender") or None,
                    blood_group=BLOOD_NORM.get(row.get("blood_group"), row.get("blood_group")) or "O Positive",
                    latitude=float(row["latitude"]) if row.get("latitude") else None,
                    longitude=float(row["longitude"]) if row.get("longitude") else None,
                    role=row.get("role") or None,
                    donor_type=row.get("donor_type") or None,
                    registration_date=parse_dt(row.get("registration_date")),
                    status=row.get("status") or "active",
                    user_donation_active_status=row.get("user_donation_active_status") or "Active",
                    donations_till_date=int(float(row["donations_till_date"])) if row.get("donations_till_date") else 0,
                    calls_to_donations_ratio=ratio,
                    total_calls=int(float(row["total_calls"])) if row.get("total_calls") else 0,
                    last_contacted_date=parse_dt(row.get("last_contacted_date")),
                    last_donation_date=parse_dt(row.get("last_donation_date")),
                    next_eligible_date=parse_dt(row.get("next_eligible_date")),
                    cycle_of_donations=cycle,
                    eligibility_status=row.get("eligibility_status") or "eligible",
                    reliability_score=50.0,
                )
                db.add(u)
                users_added += 1

        # Upsert patient (from bridge rows only)
        bridge_id = clean_id(row.get("bridge_id"))
        if bridge_id and bridge_id not in seen_patients:
            seen_patients.add(bridge_id)
            if not db.query(Patient).get(bridge_id):
                freq = 21
                try:
                    f = int(float(row.get("frequency_in_days") or 21))
                    freq = f if f > 0 else 21
                except (ValueError, TypeError):
                    pass

                p = Patient(
                    id=bridge_id,
                    blood_group=BLOOD_NORM.get(row.get("bridge_blood_group"), row.get("bridge_blood_group") or "O Positive"),
                    gender=row.get("bridge_gender") or None,
                    quantity_required=int(float(row["quantity_required"])) if row.get("quantity_required") else 1,
                    frequency_in_days=freq,
                    last_transfusion_date=parse_dt(row.get("last_transfusion_date")),
                    expected_next_transfusion_date=parse_dt(row.get("expected_next_transfusion_date")),
                    bridge_status=str(row.get("status_of_bridge")).lower() == "true",
                    latitude=float(row["latitude"]) if row.get("latitude") else None,
                    longitude=float(row["longitude"]) if row.get("longitude") else None,
                )
                db.add(p)
                patients_added += 1

        # Bridge roster (donor linked to patient)
        if bridge_id and uid and row.get("role") == "Bridge Donor":
            exists = db.query(BridgeRoster).filter_by(patient_id=bridge_id, donor_id=uid).first()
            if not exists:
                db.add(BridgeRoster(
                    patient_id=bridge_id,
                    donor_id=uid,
                    priority_rank=1,
                    score=0.0,
                    consent_status="pending",
                ))
                rosters_added += 1

        # Commit every 500 rows
        if (users_added + skipped) % 500 == 0:
            db.commit()

    db.commit()
    db.close()
    print(f"Done — {users_added} donors | {patients_added} patients | {rosters_added} bridge links | {skipped} skipped")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", required=True, help="Path to Dataset.csv")
    args = parser.parse_args()
    seed(args.csv)