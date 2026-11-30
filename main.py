"""
CareConnect Backend API (Python / FastAPI)
Run from workspace root:
    uvicorn backend.main:app --host 0.0.0.0 --port 8000
"""

import base64
import hashlib
import hmac
import json
import os
import time
from typing import Any, Dict, List, Optional
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import database as db
from .ai_engine import analyze_symptoms, rank_doctors
from .geo_utils import resolve_location

FRONTEND_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")
AUTH_SECRET = os.environ.get("CARECONNECT_SECRET", "careconnect-india-secure-key-2026")
ADMIN_ACCESS_CODE = os.environ.get("CARECONNECT_ADMIN_CODE", "CARECONNECT-ADMIN-2026")


def create_token(user: Dict[str, Any]) -> str:
    payload = {
        "uid": user["id"],
        "role": user["role"],
        "exp": int(time.time()) + 86400 * 7,
    }
    raw = base64.urlsafe_b64encode(json.dumps(payload).encode("utf-8")).decode("utf-8")
    sig = hmac.new(AUTH_SECRET.encode("utf-8"), raw.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{raw}.{sig}"


def decode_token(token: str) -> Optional[Dict[str, Any]]:
    try:
        raw, sig = token.split(".", 1)
        expected = hmac.new(AUTH_SECRET.encode("utf-8"), raw.encode("utf-8"), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected):
            return None
        payload = json.loads(base64.urlsafe_b64decode(raw.encode("utf-8")).decode("utf-8"))
        if payload.get("exp", 0) < int(time.time()):
            return None
        return payload
    except Exception:
        return None


def get_optional_user(authorization: Optional[str] = Header(default=None)) -> Optional[Dict[str, Any]]:
    if not authorization or not authorization.startswith("Bearer "):
        return None
    token = authorization.split(" ", 1)[1].strip()
    data = decode_token(token)
    if not data:
        return None
    db.init_db()
    return db.get_user_by_id(data["uid"])


def require_user(user: Optional[Dict[str, Any]] = Depends(get_optional_user)) -> Dict[str, Any]:
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required. Please log in.")
    return user


def require_doctor_or_admin(user: Dict[str, Any] = Depends(require_user)) -> Dict[str, Any]:
    if user["role"] not in ("doctor", "admin"):
        raise HTTPException(status_code=403, detail="Only Doctor or Admin accounts can access doctor registration.")
    return user


def require_admin(user: Dict[str, Any] = Depends(require_user)) -> Dict[str, Any]:
    if user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Admin access required.")
    return user

app = FastAPI(
    title="CareConnect API",
    description="AI-powered doctor discovery, symptom categorization, and multi-factor ranking platform for India.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup() -> None:
    db.init_db()


# --- Pydantic Schemas ---

class AnalyzeRequest(BaseModel):
    query: str = Field(default="", description="Disease name or symptoms description")
    address: str = Field(default="Lucknow, UP", description="Patient address, locality, city, or pincode")
    lat: Optional[float] = None
    lon: Optional[float] = None
    min_fee: Optional[int] = Field(default=None, ge=0)
    max_fee: Optional[int] = Field(default=None, ge=0)
    specialty_filter: Optional[str] = Field(default=None)
    city_filter: Optional[str] = Field(default=None)
    strict_budget: bool = False
    sort_by: str = Field(default="ai_score", description="ai_score | distance | fees_low | experience | rating")
    language: str = "en"


class DoctorCreate(BaseModel):
    name: str = Field(..., min_length=2)
    specialty: str = Field(..., min_length=2)
    specialized_diseases: str = Field(..., min_length=2)
    qualification: str = Field(..., min_length=2)
    experience_years: int = Field(..., ge=0, le=70)
    patients_treated: int = Field(..., ge=0)
    fees: int = Field(..., ge=0, le=50000)
    clinic_name: str = Field(..., min_length=2)
    address: str = Field(..., min_length=4)
    city: str = Field(..., min_length=2)
    locality: str = Field(default="")
    phone: str = Field(..., min_length=6)
    email: str = Field(default="")
    languages: str = Field(default="Hindi, English")
    availability: str = Field(default="Mon-Sat: 10:00 AM - 6:00 PM")


class ReviewCreate(BaseModel):
    patient_name: str = Field(..., min_length=2)
    rating: int = Field(..., ge=1, le=5)
    comment: str = Field(..., min_length=3)
    condition_treated: str = Field(default="")


class ConsultationCreate(BaseModel):
    doctor_id: int
    patient_name: str = Field(..., min_length=2)
    patient_phone: str = Field(..., min_length=6)
    symptoms: str = Field(..., min_length=2)
    preferred_date: str = Field(..., min_length=4)


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=3)
    password: str = Field(..., min_length=3)
    role: str = Field(..., description="patient | doctor | admin")
    admin_code: Optional[str] = Field(default=None, description="Required official code when role is admin")


class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2)
    email: str = Field(..., min_length=4)
    password: str = Field(..., min_length=4)
    role: str = Field(..., description="patient | doctor | admin")
    phone: str = Field(default="")
    admin_code: Optional[str] = Field(default=None, description="Required official code when role is admin")


class StatusUpdateRequest(BaseModel):
    status: str = Field(..., description="Confirmed | Completed | Cancelled")


def verify_admin_code_or_403(admin_code: Optional[str]) -> None:
    provided = (admin_code or "").strip()
    if not provided or not hmac.compare_digest(provided, ADMIN_ACCESS_CODE):
        raise HTTPException(
            status_code=403,
            detail="Invalid Official Admin Security Code. Admin access is restricted to authorized CareConnect officials only.",
        )


# --- Auth Endpoints ---

@app.post("/api/auth/login")
def login(payload: LoginRequest):
    db.init_db()
    if payload.role == "admin":
        verify_admin_code_or_403(payload.admin_code)

    user = db.get_user_by_email(payload.email)
    if not user or not db.verify_password(payload.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    if user["role"] != payload.role:
        raise HTTPException(
            status_code=403,
            detail=f"This account is registered as '{user['role'].title()}'. Please select the '{user['role'].title()}' login tab.",
        )
    safe_user = {
        "id": user["id"],
        "full_name": user["full_name"],
        "email": user["email"],
        "role": user["role"],
        "phone": user["phone"],
    }
    return {"token": create_token(safe_user), "user": safe_user}


@app.post("/api/auth/register")
def register(payload: RegisterRequest):
    db.init_db()
    if payload.role not in ("patient", "doctor", "admin"):
        raise HTTPException(status_code=400, detail="Invalid role selected.")
    if payload.role == "admin":
        verify_admin_code_or_403(payload.admin_code)

    existing = db.get_user_by_email(payload.email)
    if existing:
        raise HTTPException(status_code=409, detail="An account with this email already exists. Please log in.")
    created = db.create_user(
        full_name=payload.full_name,
        email=payload.email,
        password=payload.password,
        role=payload.role,
        phone=payload.phone,
    )
    return {"token": create_token(created), "user": created}


@app.get("/api/auth/me")
def auth_me(user: Dict[str, Any] = Depends(require_user)):
    return {"user": user}


# --- API Endpoints ---

@app.get("/api/health")
def health_check():
    docs = db.list_doctors()
    return {"status": "ok", "service": "CareConnect", "doctors_count": len(docs)}


@app.post("/api/analyze-and-rank")
def analyze_and_rank(payload: AnalyzeRequest):
    db.init_db()
    user_lat, user_lon, resolved_label = resolve_location(
        address=payload.address, lat=payload.lat, lon=payload.lon
    )
    analysis = analyze_symptoms(payload.query)
    doctors = db.list_doctors()

    ranking_result = rank_doctors(
        doctors=doctors,
        analysis=analysis,
        query=payload.query,
        user_lat=user_lat,
        user_lon=user_lon,
        min_fee=payload.min_fee,
        max_fee=payload.max_fee,
        specialty_filter=payload.specialty_filter,
        city_filter=payload.city_filter,
        strict_budget=payload.strict_budget,
        sort_by=payload.sort_by,
    )

    return {
        "resolved_location": {
            "label": resolved_label,
            "lat": user_lat,
            "lon": user_lon,
        },
        "analysis": analysis,
        "ranking": ranking_result,
    }


@app.get("/api/doctors")
def get_all_doctors(
    specialty: Optional[str] = None,
    city: Optional[str] = None,
    search: Optional[str] = None,
    min_fee: Optional[int] = None,
    max_fee: Optional[int] = None,
):
    db.init_db()
    doctors = db.list_doctors()
    if specialty and specialty.lower() != "all":
        doctors = [d for d in doctors if specialty.lower() in d["specialty"].lower()]
    if city and city.lower() != "all":
        doctors = [d for d in doctors if city.lower() in d["city"].lower()]
    if min_fee is not None and min_fee > 0:
        doctors = [d for d in doctors if int(d["fees"]) >= min_fee]
    if max_fee is not None and max_fee > 0:
        doctors = [d for d in doctors if int(d["fees"]) <= max_fee]
    if search:
        s = search.lower()
        doctors = [
            d
            for d in doctors
            if s in d["name"].lower()
            or s in d["specialty"].lower()
            or s in d["specialized_diseases"].lower()
            or s in d["city"].lower()
            or s in d["locality"].lower()
        ]
    return {"doctors": doctors, "count": len(doctors)}


@app.get("/api/doctors/{doctor_id}")
def get_doctor_detail(doctor_id: int):
    db.init_db()
    doc = db.get_doctor(doctor_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Doctor not found")
    return doc


@app.post("/api/doctors")
def register_doctor(payload: DoctorCreate, user: Dict[str, Any] = Depends(require_doctor_or_admin)):
    db.init_db()
    full_loc_query = f"{payload.locality} {payload.city} {payload.address}"
    lat, lon, _ = resolve_location(address=full_loc_query)

    # Small deterministic jitter based on name so multiple new doctors in same city don't sit on exact same pixel
    jitter = ((sum(ord(c) for c in payload.name) % 20) - 10) * 0.0012
    data = payload.model_dump()
    data["lat"] = lat + jitter
    data["lon"] = lon - jitter
    if not data["locality"]:
        data["locality"] = payload.city
    # Doctor-submitted profiles require official Admin verification; Admin-added profiles are auto-verified
    data["verified"] = 1 if user["role"] == "admin" else 0

    created = db.create_doctor(data)
    status_msg = (
        "Doctor profile registered and verified by Admin!"
        if data["verified"]
        else "Doctor profile submitted! Marked as Pending Official Admin Verification."
    )
    return {
        "message": status_msg,
        "doctor": created,
    }


# --- Admin Management Endpoints ---

@app.get("/api/admin/overview")
def admin_overview(admin: Dict[str, Any] = Depends(require_admin)):
    db.init_db()
    return db.get_admin_overview()


@app.patch("/api/admin/doctors/{doctor_id}/verify")
def admin_toggle_verify(doctor_id: int, admin: Dict[str, Any] = Depends(require_admin)):
    db.init_db()
    updated = db.toggle_doctor_verified(doctor_id)
    if not updated:
        raise HTTPException(status_code=404, detail="Doctor not found")
    return {"doctor": updated}


@app.delete("/api/admin/doctors/{doctor_id}")
def admin_delete_doctor(doctor_id: int, admin: Dict[str, Any] = Depends(require_admin)):
    db.init_db()
    ok = db.delete_doctor(doctor_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Doctor not found")
    return {"deleted": True, "doctor_id": doctor_id}


@app.patch("/api/admin/consultations/{booking_id}")
def admin_update_booking(booking_id: int, payload: StatusUpdateRequest, admin: Dict[str, Any] = Depends(require_admin)):
    db.init_db()
    updated = db.update_consultation_status(booking_id, payload.status)
    if not updated:
        raise HTTPException(status_code=404, detail="Consultation booking not found")
    return {"consultation": updated}


@app.delete("/api/admin/reviews/{review_id}")
def admin_delete_review(review_id: int, admin: Dict[str, Any] = Depends(require_admin)):
    db.init_db()
    ok = db.delete_review(review_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Review not found")
    return {"deleted": True, "review_id": review_id}


@app.post("/api/doctors/{doctor_id}/reviews")
def post_review(doctor_id: int, payload: ReviewCreate):
    db.init_db()
    updated = db.add_review(
        doctor_id=doctor_id,
        patient_name=payload.patient_name,
        rating=payload.rating,
        comment=payload.comment,
        condition_treated=payload.condition_treated,
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Doctor not found")
    return {
        "message": "Review submitted! Doctor ranking updated.",
        "doctor": updated,
    }


@app.post("/api/consultations")
def book_consultation(payload: ConsultationCreate):
    db.init_db()
    booking = db.create_consultation(
        doctor_id=payload.doctor_id,
        patient_name=payload.patient_name,
        patient_phone=payload.patient_phone,
        symptoms=payload.symptoms,
        preferred_date=payload.preferred_date,
    )
    if not booking:
        raise HTTPException(status_code=404, detail="Doctor not found")
    return booking


# --- Static Frontend Hosting ---

if os.path.isdir(FRONTEND_DIR):
    app.mount("/assets", StaticFiles(directory=os.path.join(FRONTEND_DIR, "assets")), name="assets")

    @app.get("/styles.css")
    def serve_css():
        return FileResponse(os.path.join(FRONTEND_DIR, "styles.css"), media_type="text/css")

    @app.get("/i18n.js")
    def serve_i18n():
        return FileResponse(os.path.join(FRONTEND_DIR, "i18n.js"), media_type="application/javascript")

    @app.get("/app.js")
    def serve_js():
        return FileResponse(os.path.join(FRONTEND_DIR, "app.js"), media_type="application/javascript")

    @app.get("/")
    def serve_index():
        return FileResponse(os.path.join(FRONTEND_DIR, "index.html"), media_type="text/html")
