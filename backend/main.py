from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import donors, blood_requests, patients, admin, notifications
from app.core.database import engine
from app.models import base

base.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Blood Warriors API", version="1.0")

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

app.include_router(donors.router, prefix="/donors", tags=["Donors"])
app.include_router(blood_requests.router, prefix="/requests", tags=["Requests"])
app.include_router(patients.router, prefix="/patients", tags=["Patients"])
app.include_router(admin.router, prefix="/admin", tags=["Admin"])
app.include_router(notifications.router, prefix="/notifications", tags=["Notifications"])

@app.get("/health")
def health():
    return {"status": "ok"}