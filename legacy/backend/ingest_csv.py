# ingest_local.py
import os
import sys
import pandas as pd
from datetime import datetime

# Dynamically append the current root path to prevent ModuleNotFoundError
current_root = os.path.abspath(os.path.dirname(__file__))
if current_root not in sys.path:
    sys.path.insert(0, current_root)

# Import Base directly from the database manager module
from app.database import engine, SessionLocal, Base
# Import models to force table schemas to register themselves onto Base.metadata
from app import models

def clean_date(val):
    if pd.isna(val) or str(val).strip() == "" or str(val).lower() == "nan":
        return None
    try:
        date_str = str(val).split(" ")[0]
        return datetime.strptime(date_str, "%Y-%m-%d").date()
    except Exception:
        return None

def clean_float(val, default=0.0):
    try:
        if pd.isna(val): return default
        return float(val)
    except:
        return default

def clean_int(val, default=0):
    try:
        if pd.isna(val): return default
        return int(float(val))
    except:
        return default

def run_ingestion():
    csv_path = "Dataset.csv"
    if not os.path.exists(csv_path):
        print(f"[!] Error: Could not find '{csv_path}' in the current folder: {os.getcwd()}")
        print("Please make sure your Dataset.csv is placed at the root level alongside this script.")
        return

    print(f"[*] Standalone ingestion loop active. Loading file: {csv_path}")
    df = pd.read_csv(csv_path)
    db = SessionLocal()
    
    try:
        print("[*] Re-initializing local SQLite database tables...")
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        
        users_to_add = {}
        profiles_to_add = {}  # CHANGED: Tracked as a dict to enforce unique user_id constraints
        bridges_to_add = {}
        
        for idx, row in df.iterrows():
            uid = str(row['user_id']).strip()
            
            # 1. Map and Deduplicate Users
            if uid not in users_to_add:
                users_to_add[uid] = models.UserModel(
                    user_id=uid,
                    role=str(row['role']),
                    role_status=bool(row['role_status']),
                    user_donation_active_status=str(row['user_donation_active_status']) if not pd.isna(row['user_donation_active_status']) else "Active",
                    inactive_trigger_comment=str(row['inactive_trigger_comment']) if not pd.isna(row['inactive_trigger_comment']) else None
                )
            else:
                # Upgrade user role if an earlier row was less specific
                if users_to_add[uid].role in ['Volunteer', 'Guest', 'nan'] and str(row['role']) not in ['Volunteer', 'Guest', 'nan']:
                    users_to_add[uid].role = str(row['role'])
            
            # 2. Map and Deduplicate Medical Profiles (One per unique user_id)
            # Smart Merge: Prefer rows with descriptive donor_type attributes over generic 'Other' values
            if uid not in profiles_to_add or (profiles_to_add[uid].donor_type == 'Other' and str(row['donor_type']) != 'Other'):
                profiles_to_add[uid] = models.MedicalProfileModel(
                    profile_id=f"prof_{idx}",
                    user_id=uid,
                    blood_group=str(row['blood_group']) if not pd.isna(row['blood_group']) else None,
                    gender=str(row['gender']) if not pd.isna(row['gender']) else None,
                    latitude=clean_float(row['latitude'], None),
                    longitude=clean_float(row['longitude'], None),
                    donor_type=str(row['donor_type']) if not pd.isna(row['donor_type']) else "Other",
                    last_contacted_date=clean_date(row['last_contacted_date']),
                    last_donation_date=clean_date(row['last_donation_date']),
                    next_eligible_date=clean_date(row['next_eligible_date']),
                    donations_till_date=clean_float(row['donations_till_date'], 0.0),
                    eligibility_status=str(row['eligibility_status']) if not pd.isna(row['eligibility_status']) else "eligible",
                    cycle_of_donations=clean_int(row['cycle_of_donations'], 0),
                    total_calls=clean_int(row['total_calls'], 0),
                    calls_to_donations_ratio=clean_float(row['calls_to_donations_ratio'], 0.00)
                )
            
            # 3. Map and Deduplicate Active Blood Bridges
            bid = row['bridge_id']
            if not pd.isna(bid) and str(bid).strip() != "":
                bid_str = str(bid).strip()
                if bid_str not in bridges_to_add:
                    bridges_to_add[bid_str] = models.BloodBridgeGroupModel(
                        bridge_id=bid_str,
                        patient_user_id=uid,
                        bridge_gender=str(row['bridge_gender']) if not pd.isna(row['bridge_gender']) else None,
                        bridge_blood_group=str(row['bridge_blood_group']) if not pd.isna(row['bridge_blood_group']) else "Unknown",
                        quantity_required=clean_float(row['quantity_required'], 1.0),
                        last_transfusion_date=clean_date(row['last_transfusion_date']),
                        expected_next_transfusion_date=clean_date(row['expected_next_transfusion_date']),
                        frequency_in_days=clean_int(row['frequency_in_days'], 21),
                        status_of_bridge=bool(row['status_of_bridge']) if not pd.isna(row['status_of_bridge']) else True
                    )
        
        print(f"[+] Committing {len(users_to_add)} Cleaned Unique User Nodes...")
        db.bulk_save_objects(list(users_to_add.values()))
        
        print(f"[+] Committing {len(profiles_to_add)} Unique Medical Location Profiles...")
        db.bulk_save_objects(list(profiles_to_add.values()))
        
        if bridges_to_add:
            print(f"[+] Committing {len(bridges_to_add)} Running Blood Bridge Links...")
            db.bulk_save_objects(list(bridges_to_add.values()))
            
        db.commit()
        print("[=======] Local SQLite Ingestion Successful! [=======]")
        print(f"Generated Database file: {os.path.join(current_root, 'blood_warriors_local.db')}")
        
    except Exception as e:
        db.rollback()
        print(f"[!] Processing failed, rolling back. Error details: {str(e)}")
    finally:
        db.close()

if __name__ == "__main__":
    run_ingestion()