"""
API Routes for HomzDoctor.
Defines all RESTful endpoints for the healthcare platform.
"""

from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from fastapi.security import HTTPBearer
from typing import List, Optional
import uuid
import json
import logging
from pathlib import Path
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from schemas.medical import *
from core.database import get_db
from core.security import hash_password, verify_password, create_access_token
from api.deps import get_current_user, require_doctor
from models.medical import (
    User as UserModel,
    UserProfile as UserProfileModel,
    MedicalRecord as MedicalRecordModel,
    DoctorReview as DoctorReviewModel,
    Prescription as PrescriptionModel,
    Pharmacy as PharmacyModel,
    Appointment as AppointmentModel,
    MedicationAdherence as MedicationAdherenceModel,
    AnalysisRun as AnalysisRunModel,
)
from services.medical import (
    LVLMDiagnosticService,
    PharmacyService,
    PatientAssistantService,
    EscalationService,
)
from services.safety_engine import (
    EMERGENCY_NOW,
    HUMAN_REVIEW_REQUIRED,
    INSUFFICIENT_DATA,
    LOW_RISK_INFORMATION_ONLY,
    MODEL_UNAVAILABLE,
    SafetyEngineError,
    assess as safety_assess,
    unavailable_assessment,
)
from services.model_guidance import get_model_guidance_service
from core.config import BASE_DIR, settings
from core.file_storage import DatabaseFileStore, LocalFileStore, UploadValidationError, is_generated_name
from core.policy import registration_role, validate_record_update

router = APIRouter()
logger = logging.getLogger(__name__)
security = HTTPBearer()

# Agent-backed services (singletons; load their model clients lazily).
lvlm_service = LVLMDiagnosticService()
pharmacy_service = PharmacyService()
patient_assistant_service = PatientAssistantService()
escalation_service = EscalationService()
file_store = (
    LocalFileStore(settings.upload_dir, max_bytes=settings.MAX_FILE_SIZE)
    if settings.UPLOAD_STORAGE != "database"
    else None
)
database_store = DatabaseFileStore(max_bytes=settings.MAX_FILE_SIZE)


def _use_database_storage() -> bool:
    return settings.UPLOAD_STORAGE == "database"


def _delete_generated_filename(filename: str) -> None:
    try:
        if file_store is not None:
            file_store.delete_generated(filename)
    except OSError:
        logger.exception("Unable to remove generated medical upload during cleanup")


async def _save_upload(db: AsyncSession, filename: str, content: bytes, content_type: str) -> tuple[str, int]:
    """Persist an upload via the configured store; returns (file_path, size)."""
    if _use_database_storage():
        ref = await database_store.save(db, filename, content, content_type=content_type)
        return f"{settings.upload_dir.name}/{ref.name}", ref.size
    if file_store is None:
        raise UploadValidationError("Local upload storage is disabled")
    saved = file_store.save(filename, content)
    relative_path = saved.path.relative_to(settings.upload_dir.resolve()).as_posix()
    return f"{settings.upload_dir.name}/{relative_path}", saved.size


async def _cleanup_generated_upload(file_path: Optional[str], db: Optional[AsyncSession] = None) -> None:
    """Remove only app-generated uploads referenced through the configured store."""
    prefix = f"{settings.upload_dir.name}/"
    if not isinstance(file_path, str) or not file_path.startswith(prefix):
        return
    filename = file_path[len(prefix) :]
    if "/" in filename or "\\" in filename or not is_generated_name(filename):
        return
    if _use_database_storage():
        if db is not None:
            await database_store.delete_generated(db, filename)
        return
    _delete_generated_filename(filename)


async def _index_record(record: MedicalRecordModel) -> None:
    """Best-effort: embed a record's findings/diagnosis for retrieval in chat.

    No-op when the vector store isn't configured. Never raises to the caller.
    """
    text_parts = [p for p in (record.findings, record.diagnosis, record.doctor_notes) if p]
    if not text_parts:
        return
    try:
        from services.vector_store import get_vector_store

        store = get_vector_store()
        if not store.available():
            return
        await store.upsert(
            [
                {
                    "text": " ".join(text_parts),
                    "payload": {
                        "source": "record",
                        "title": f"{record.record_type} record #{record.id}",
                        "patient_id": record.patient_id,
                        "status": record.status,
                    },
                }
            ]
        )
    except Exception:
        pass


@router.get("/status")
async def system_status(doctor: UserModel = Depends(require_doctor)):
    """Report which subsystems are actually live (DB, AI models, vector DB).

    Makes silent fallbacks visible: if the AI or database isn't configured on
    the deployment, this endpoint says so instead of the app pretending to work.
    """
    from core.config import settings
    from core.database import check_db
    from services.vector_store import get_vector_store

    db = await check_db()
    vector_status = get_vector_store().status()
    ai_configured = bool(settings.HF_TOKEN or settings.local_llm_configured)
    return {
        "service": "homzdoctor-api",
        "version": "0.1.0",
        "database": {
            "connected": bool(db.get("connected")),
            "ephemeral": bool(db.get("ephemeral")),
        },
        "ai": {
            "configured": ai_configured,
            "llm": {
                "available": bool(settings.LOCAL_LLM_BASE_URL or settings.HF_TOKEN),
                "model": settings.LOCAL_LLM_MODEL if settings.local_llm_configured else settings.HF_MODEL,
            },
            "vlm": {"available": lvlm_service.available, "model": settings.HF_VLM_MODEL},
            "note": None if ai_configured else "HF_TOKEN not set — AI agents return fallback responses.",
            "local_llm": {
                "configured": settings.local_llm_configured,
                "model": settings.LOCAL_LLM_MODEL,
            },
        },
        "vector_db": {
            "available": bool(vector_status.get("available")),
            "configured": bool(vector_status.get("url_configured")),
        },
    }


@router.post("/auth/register", response_model=User, status_code=status.HTTP_201_CREATED)
async def register_user(payload: UserCreate, db: AsyncSession = Depends(get_db)):
    """Register a new user (patient or doctor)."""
    try:
        role = registration_role(payload.role.value)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    existing = (
        await db.execute(select(UserModel).where(UserModel.email == payload.email))
    ).scalar_one_or_none()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )

    user = UserModel(
        email=payload.email,
        hashed_password=hash_password(payload.password),
        full_name=payload.full_name,
        role=role,
        is_active=True,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    return user


@router.post("/auth/login", response_model=Token)
async def login_user(credentials: LoginRequest, db: AsyncSession = Depends(get_db)):
    """Authenticate a user and return a JWT access token."""
    user = (
        await db.execute(select(UserModel).where(UserModel.email == credentials.email))
    ).scalar_one_or_none()
    if not user or not verify_password(credentials.password, user.hashed_password) or not user.is_active:
        # Keep one response for nonexistent, incorrect-password, and inactive accounts.
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )

    token = create_access_token(subject=str(user.id))
    return Token(access_token=token)


@router.get("/auth/me", response_model=User)
async def read_current_user(current_user: UserModel = Depends(get_current_user)):
    """Return the currently authenticated user."""
    return current_user


# --- Profile & account settings ---------------------------------------------

# Fields that live on the user_profiles row (everything except full_name).
_PROFILE_FIELDS = (
    "phone", "avatar_url", "bio", "gender", "date_of_birth", "address", "city",
    "country", "specialty", "license_number", "hospital", "years_experience",
    "qualifications", "consultation_fee", "language", "timezone", "theme",
    "notify_email", "notify_sms", "notify_push", "notify_whatsapp",
)


async def _get_or_create_profile(db: AsyncSession, user_id: int) -> UserProfileModel:
    """Fetch the user's profile row, creating a blank one on first access."""
    profile = (
        await db.execute(select(UserProfileModel).where(UserProfileModel.user_id == user_id))
    ).scalar_one_or_none()
    if profile is None:
        profile = UserProfileModel(user_id=user_id)
        db.add(profile)
        await db.commit()
        await db.refresh(profile)
    return profile


def _build_profile(user: UserModel, profile: UserProfileModel) -> Profile:
    """Merge the user identity + profile row into a single response model."""
    data = {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role,
        "is_active": user.is_active,
        "created_at": user.created_at,
    }
    for field in _PROFILE_FIELDS:
        data[field] = getattr(profile, field)
    return Profile(**data)


@router.get("/users/me/profile", response_model=Profile)
async def get_my_profile(
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user),
):
    """Get the authenticated user's full profile (identity + extended fields)."""
    profile = await _get_or_create_profile(db, current_user.id)
    return _build_profile(current_user, profile)


@router.put("/users/me/profile", response_model=Profile)
async def update_my_profile(
    payload: ProfileUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user),
):
    """Update the authenticated user's profile (partial update)."""
    profile = await _get_or_create_profile(db, current_user.id)
    updates = payload.model_dump(exclude_unset=True)

    # full_name lives on the user row.
    if "full_name" in updates:
        new_name = (updates.pop("full_name") or "").strip()
        if new_name:
            current_user.full_name = new_name

    for field, value in updates.items():
        if field in _PROFILE_FIELDS:
            setattr(profile, field, value)

    await db.commit()
    await db.refresh(profile)
    await db.refresh(current_user)
    return _build_profile(current_user, profile)


@router.put("/users/me/password")
async def change_my_password(
    payload: PasswordChange,
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user),
):
    """Change the authenticated user's password (requires the current one)."""
    if not verify_password(payload.current_password, current_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )
    if len(payload.new_password) < 8:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password must be at least 8 characters",
        )
    current_user.hashed_password = hash_password(payload.new_password)
    await db.commit()
    return {"message": "Password updated"}


# Avatar upload limits.
_AVATAR_MAX_BYTES = settings.MAX_AVATAR_FILE_SIZE
_AVATAR_MAX_PIXELS = 20_000_000
_AVATAR_SIZE = 256  # output square px
_AVATAR_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif"}


def _encode_avatar(raw: bytes) -> str:
    """Compress an uploaded image to a small square JPEG base64 data URL.

    Returns a ``data:image/jpeg;base64,...`` string stored directly in SQLite.
    """
    import base64
    import io

    try:
        from PIL import Image
    except Exception as exc:  # pragma: no cover
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Image processing library (Pillow) is not installed.",
        ) from exc

    try:
        with Image.open(io.BytesIO(raw)) as source:
            w, h = source.size
            if w <= 0 or h <= 0 or w * h > _AVATAR_MAX_PIXELS:
                raise ValueError("Image dimensions exceed the avatar limit")
            img = source.convert("RGB")
        # Center-crop to a square, then resize.
        side = min(w, h)
        left, top = (w - side) // 2, (h - side) // 2
        img = img.crop((left, top, left + side, top + side))
        img = img.resize((_AVATAR_SIZE, _AVATAR_SIZE))
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=85)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is not a valid image.",
        ) from exc

    encoded = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/jpeg;base64,{encoded}"


@router.post("/users/me/avatar", response_model=Profile)
async def upload_my_avatar(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user),
):
    """Upload a profile picture. The compressed image is stored in the database."""
    import os

    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext and ext not in _AVATAR_EXTS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported image type '{ext}'.",
        )

    raw = await file.read(_AVATAR_MAX_BYTES + 1)
    if len(raw) > _AVATAR_MAX_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Image is too large (max 8 MB).",
        )

    profile = await _get_or_create_profile(db, current_user.id)
    profile.avatar_url = _encode_avatar(raw)
    await db.commit()
    await db.refresh(profile)
    return _build_profile(current_user, profile)


@router.delete("/users/me/avatar", response_model=Profile)
async def delete_my_avatar(
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user),
):
    """Remove the profile picture."""
    profile = await _get_or_create_profile(db, current_user.id)
    profile.avatar_url = None
    await db.commit()
    await db.refresh(profile)
    return _build_profile(current_user, profile)


# Medical Records
@router.post("/medical/records", response_model=MedicalRecord, status_code=status.HTTP_201_CREATED)
async def create_medical_record(
    payload: MedicalRecordCreate,
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user),
):
    """Create a new medical record for the authenticated patient."""
    if payload.file_path:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Upload the medical file through the record upload endpoint; file paths are server-managed.",
        )
    record = MedicalRecordModel(
        patient_id=current_user.id,
        record_type=payload.record_type,
        file_path=payload.file_path,
        # Clinical conclusions are created by analysis and clinician review,
        # never by patient intake fields.
        findings=None,
        diagnosis=None,
        status="pending",
    )
    db.add(record)
    await db.commit()
    await db.refresh(record)
    await _index_record(record)  # embed findings for retrieval-augmented chat
    return record


@router.get("/medical/records", response_model=List[MedicalRecord])
async def list_medical_records(
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user),
):
    """List the authenticated patient's medical records (newest first)."""
    result = await db.execute(
        select(MedicalRecordModel)
        .where(MedicalRecordModel.patient_id == current_user.id)
        .order_by(MedicalRecordModel.created_at.desc())
    )
    return result.scalars().all()


@router.get("/medical/records/{record_id}", response_model=MedicalRecord)
async def get_medical_record(
    record_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user),
):
    """Retrieve a single medical record owned by the authenticated patient."""
    record = (
        await db.execute(
            select(MedicalRecordModel).where(
                MedicalRecordModel.id == record_id,
                MedicalRecordModel.patient_id == current_user.id,
            )
        )
    ).scalar_one_or_none()
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")
    return record


@router.put("/medical/records/{record_id}", response_model=MedicalRecord)
async def update_medical_record(
    record_id: int,
    payload: MedicalRecordUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user),
):
    """Update fields of a medical record owned by the authenticated patient."""
    record = (
        await db.execute(
            select(MedicalRecordModel).where(
                MedicalRecordModel.id == record_id,
                MedicalRecordModel.patient_id == current_user.id,
            )
        )
    ).scalar_one_or_none()
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")

    # Patients can edit intake metadata, never clinical conclusions.
    try:
        updates = validate_record_update(
            payload.model_dump(exclude_unset=True),
            doctor_reviewed=bool(record.doctor_reviewed),
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    for field, value in updates.items():
        setattr(record, field, value)

    await db.commit()
    await db.refresh(record)
    return record


@router.delete("/medical/records/{record_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_medical_record(
    record_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user),
):
    """Delete a medical record owned by the authenticated patient."""
    record = (
        await db.execute(
            select(MedicalRecordModel).where(
                MedicalRecordModel.id == record_id,
                MedicalRecordModel.patient_id == current_user.id,
            )
        )
    ).scalar_one_or_none()
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")

    stored_file_path = record.file_path
    await db.delete(record)
    await db.commit()
    await _cleanup_generated_upload(stored_file_path, db)


@router.post("/medical/records/{record_id}/upload")
async def upload_medical_file(
    record_id: int,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user),
):
    """Persist a medical upload privately and attach it to its owner's record."""
    record = (
        await db.execute(
            select(MedicalRecordModel).where(
                MedicalRecordModel.id == record_id,
                MedicalRecordModel.patient_id == current_user.id,
            )
        )
    ).scalar_one_or_none()
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")

    raw = await file.read(settings.MAX_FILE_SIZE + 1)
    if len(raw) > settings.MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Medical file exceeds the configured size limit",
        )
    try:
        relative_path, saved_size = await _save_upload(
            db, file.filename or "upload", raw, file.content_type or "application/octet-stream"
        )
    except UploadValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    metadata = dict(record.file_metadata or {})
    metadata.update(
        {
            "original_filename": file.filename or "upload",
            "content_type": file.content_type or "application/octet-stream",
            "size": saved_size,
        }
    )
    previous_file_path = record.file_path
    record.file_path = relative_path
    record.file_metadata = metadata
    try:
        await db.commit()
    except Exception:
        await db.rollback()
        await _cleanup_generated_upload(relative_path, db)
        raise
    if previous_file_path != relative_path:
        await _cleanup_generated_upload(previous_file_path, db)
    await db.refresh(record)
    return {
        "message": "File uploaded",
        "recordId": record.id,
        "filePath": relative_path,
        "size": saved_size,
        "contentType": file.content_type or "application/octet-stream",
    }


# Doctor — review workflow (doctor/admin only)
def _record_with_patient(record: MedicalRecordModel, patient: Optional[UserModel]) -> dict:
    """Serialize a record plus its patient's name/email for the doctor view."""
    return {
        "id": record.id,
        "patientId": record.patient_id,
        "patientName": patient.full_name if patient else None,
        "patientEmail": patient.email if patient else None,
        "recordType": record.record_type,
        "filePath": record.file_path,
        "findings": record.findings,
        "diagnosis": record.diagnosis,
        "confidenceScore": record.confidence_score,
        "doctorReviewed": record.doctor_reviewed,
        "doctorNotes": record.doctor_notes,
        "status": record.status,
        "createdAt": record.created_at,
    }


@router.get("/doctors/dashboard")
async def get_doctor_dashboard(
    db: AsyncSession = Depends(get_db),
    doctor: UserModel = Depends(require_doctor),
):
    """Doctor dashboard stats: pending reviews, reviewed, patients, prescriptions."""
    records = (await db.execute(select(MedicalRecordModel))).scalars().all()
    pending = [r for r in records if not r.doctor_reviewed and r.status == "pending"]
    reviewed = [r for r in records if r.doctor_reviewed]
    patient_ids = {r.patient_id for r in records}
    rx = (await db.execute(select(PrescriptionModel))).scalars().all()
    pending_rx = [p for p in rx if not p.approved]
    return {
        "pendingReviews": len(pending),
        "reviewedRecords": len(reviewed),
        "totalRecords": len(records),
        "patients": len(patient_ids),
        "pendingPrescriptions": len(pending_rx),
    }


@router.get("/doctors/records/pending")
async def list_pending_reviews(
    db: AsyncSession = Depends(get_db),
    doctor: UserModel = Depends(require_doctor),
):
    """List medical records (across all patients) awaiting doctor review."""
    records = (
        await db.execute(
            select(MedicalRecordModel)
            .where(MedicalRecordModel.doctor_reviewed == False)  # noqa: E712
            .order_by(MedicalRecordModel.created_at.desc())
        )
    ).scalars().all()
    patients = {
        u.id: u for u in (await db.execute(select(UserModel))).scalars().all()
    }
    return [_record_with_patient(r, patients.get(r.patient_id)) for r in records]


@router.post("/doctors/review/{record_id}")
async def doctor_review(
    record_id: int,
    review: DoctorReviewAction,
    db: AsyncSession = Depends(get_db),
    doctor: UserModel = Depends(require_doctor),
):
    """Doctor approves / modifies / rejects AI findings on any patient's record."""
    record = (
        await db.execute(select(MedicalRecordModel).where(MedicalRecordModel.id == record_id))
    ).scalar_one_or_none()
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")

    action = (review.action or "").lower()
    if action not in ("approve", "modify", "reject"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid action")

    # Apply optional clinician edits.
    if review.diagnosis is not None:
        record.diagnosis = review.diagnosis
    if review.findings is not None:
        record.findings = review.findings
    if review.notes is not None:
        record.doctor_notes = review.notes

    record.doctor_reviewed = True
    record.status = {"approve": "approved", "modify": "reviewed", "reject": "rejected"}[action]

    # Audit trail row.
    db.add(
        DoctorReviewModel(
            record_id=record.id,
            doctor_id=doctor.id,
            action=action,
            notes=review.notes,
            prescription=review.prescription or {},
        )
    )
    await db.commit()
    await db.refresh(record)
    await _index_record(record)  # re-embed with the clinician's approved findings

    patient = (
        await db.execute(select(UserModel).where(UserModel.id == record.patient_id))
    ).scalar_one_or_none()
    return _record_with_patient(record, patient)


# Prescriptions
@router.post("/prescriptions", response_model=Prescription, status_code=status.HTTP_201_CREATED)
async def create_prescription(
    payload: PrescriptionCreate,
    db: AsyncSession = Depends(get_db),
    doctor: UserModel = Depends(require_doctor),
):
    """Create a draft prescription for a clinician-reviewed patient record."""
    record = (
        await db.execute(
            select(MedicalRecordModel).where(
                MedicalRecordModel.id == payload.record_id,
                MedicalRecordModel.patient_id == payload.patient_id,
            )
        )
    ).scalar_one_or_none()
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient record not found")
    if not record.doctor_reviewed or record.status == "rejected":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A prescription requires a clinician-reviewed, non-rejected record",
        )
    prescription = PrescriptionModel(
        doctor_id=doctor.id,
        patient_id=payload.patient_id,
        record_id=payload.record_id,
        medications=payload.medications,
        approved=False,
    )
    db.add(prescription)
    await db.commit()
    await db.refresh(prescription)
    return prescription


@router.get("/prescriptions", response_model=List[Prescription])
async def list_prescriptions(
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user),
):
    """List the authenticated patient's prescriptions (newest first)."""
    result = await db.execute(
        select(PrescriptionModel)
        .where(PrescriptionModel.patient_id == current_user.id)
        .order_by(PrescriptionModel.created_at.desc())
    )
    return result.scalars().all()


@router.get("/prescriptions/{prescription_id}", response_model=Prescription)
async def get_prescription(
    prescription_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user),
):
    """Retrieve a prescription owned by the authenticated patient."""
    prescription = (
        await db.execute(
            select(PrescriptionModel).where(
                PrescriptionModel.id == prescription_id,
                PrescriptionModel.patient_id == current_user.id,
            )
        )
    ).scalar_one_or_none()
    if prescription is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Prescription not found")
    return prescription


@router.put("/prescriptions/{prescription_id}/approve", response_model=Prescription)
async def approve_prescription(
    prescription_id: int,
    db: AsyncSession = Depends(get_db),
    doctor: UserModel = Depends(require_doctor),
):
    """Mark a prescription as approved."""
    prescription = (
        await db.execute(
            select(PrescriptionModel).where(PrescriptionModel.id == prescription_id)
        )
    ).scalar_one_or_none()
    if prescription is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Prescription not found")
    if doctor.role != "admin" and prescription.doctor_id != doctor.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only the prescribing doctor can approve")
    prescription.approved = True
    await db.commit()
    await db.refresh(prescription)
    return prescription


# Pharmacy
@router.get("/pharmacies/search")
async def search_pharmacies(
    lat: Optional[float] = None,
    lon: Optional[float] = None,
    radius_km: int = 5,
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user),
):
    """Search nearby pharmacies, ranked by distance from (lat, lon).

    Pulls pharmacy candidates from the DB and lets the LLM pharmacy agent rank
    them by real distance (or query Google Places live if GOOGLE_MAPS_API_KEY
    is configured). If no coordinates are supplied, returns the full list.
    """
    result = await db.execute(select(PharmacyModel).order_by(PharmacyModel.name))
    pharmacies = [
        {
            "id": p.id,
            "name": p.name,
            "address": p.address,
            "latitude": p.latitude,
            "longitude": p.longitude,
            "phone": p.phone,
            "is_open": p.is_open,
        }
        for p in result.scalars().all()
    ]
    return await pharmacy_service.find_nearby_pharmacies(
        lat=lat, lon=lon, radius_km=radius_km, pharmacies=pharmacies
    )


@router.get("/pharmacies/{pharmacy_id}/inventory")
async def check_pharmacy_inventory(pharmacy_id: int, drug_name: Optional[str] = None):
    """Check pharmacy medication inventory."""
    return {"pharmacy_id": pharmacy_id, "inventory": []}


@router.post("/pharmacies/{pharmacy_id}/order")
async def place_order(
    pharmacy_id: int,
    order_data: dict,
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user),
):
    """Place a medication order for a DOCTOR-APPROVED prescription.

    Body: ``{"prescription_id": int, "patient_confirmed": bool}``. The order is
    assembled by the LLM pharmacy agent; it will refuse unless the prescription
    is approved and the patient has confirmed.
    """
    pharmacy = (
        await db.execute(select(PharmacyModel).where(PharmacyModel.id == pharmacy_id))
    ).scalar_one_or_none()
    if pharmacy is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pharmacy not found")

    prescription_id = order_data.get("prescription_id")
    prescription = (
        await db.execute(
            select(PrescriptionModel).where(
                PrescriptionModel.id == prescription_id,
                PrescriptionModel.patient_id == current_user.id,
            )
        )
    ).scalar_one_or_none()
    if prescription is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Prescription not found")

    return await pharmacy_service.place_order(
        pharmacy={"id": pharmacy.id, "name": pharmacy.name, "address": pharmacy.address},
        prescription={"approved": prescription.approved, "medications": prescription.medications},
        patient_confirmed=bool(order_data.get("patient_confirmed")),
        order_id=None,
    )


# Medication Adherence
@router.post("/adherence/log")
async def log_medication(
    adherence: MedicationAdherenceLog,
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user),
):
    """Log an adherence event for one of the patient's prescriptions."""
    prescription = (
        await db.execute(
            select(PrescriptionModel).where(
                PrescriptionModel.id == adherence.prescription_id,
                PrescriptionModel.patient_id == current_user.id,
            )
        )
    ).scalar_one_or_none()
    if prescription is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Prescription not found")
    if adherence.status not in {"pending", "taken", "skipped", "missed"}:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid adherence status")
    entry = MedicationAdherenceModel(
        prescription_id=adherence.prescription_id,
        medication_name=adherence.medication_name,
        scheduled_time=adherence.scheduled_time,
        status=adherence.status,
        taken_at=adherence.taken_at,
    )
    db.add(entry)
    await db.commit()
    await db.refresh(entry)
    return {"message": "Adherence logged", "adherenceId": entry.id}


@router.get("/adherence/patient/{patient_id}")
async def get_patient_adherence(
    patient_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user),
):
    """Get the authenticated patient's medication adherence history."""
    if patient_id != current_user.id and current_user.role not in {"doctor", "admin"}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Patient access required")
    result = await db.execute(
        select(MedicationAdherenceModel)
        .join(PrescriptionModel, MedicationAdherenceModel.prescription_id == PrescriptionModel.id)
        .where(PrescriptionModel.patient_id == patient_id)
        .order_by(MedicationAdherenceModel.scheduled_time.desc())
    )
    entries = result.scalars().all()
    return {
        "patientId": patient_id,
        "adherenceHistory": [
            MedicationAdherence.model_validate(entry).model_dump(by_alias=True)
            for entry in entries
        ],
    }


@router.get("/adherence/patient/{patient_id}/score")
async def get_adherence_score(
    patient_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user),
):
    """Calculate the authenticated patient's taken-event percentage."""
    if patient_id != current_user.id and current_user.role not in {"doctor", "admin"}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Patient access required")
    result = await db.execute(
        select(MedicationAdherenceModel)
        .join(PrescriptionModel, MedicationAdherenceModel.prescription_id == PrescriptionModel.id)
        .where(PrescriptionModel.patient_id == patient_id)
    )
    entries = result.scalars().all()
    taken = sum(entry.status == "taken" for entry in entries)
    score = round((taken / len(entries)) * 100, 1) if entries else 0.0
    return {"patientId": patient_id, "score": score, "events": len(entries)}


# Appointments
@router.post("/appointments", response_model=Appointment, status_code=status.HTTP_201_CREATED)
async def create_appointment(
    payload: AppointmentCreate,
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user),
):
    """Schedule a doctor appointment for the authenticated patient."""
    appointment = AppointmentModel(
        patient_id=current_user.id,
        reason=payload.reason,
        scheduled_time=payload.scheduled_time,
        status="scheduled",
    )
    db.add(appointment)
    await db.commit()
    await db.refresh(appointment)
    return appointment


@router.get("/appointments", response_model=List[Appointment])
async def list_appointments(
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user),
):
    """List the authenticated patient's appointments (soonest first)."""
    result = await db.execute(
        select(AppointmentModel)
        .where(AppointmentModel.patient_id == current_user.id)
        .order_by(AppointmentModel.scheduled_time.desc())
    )
    return result.scalars().all()


@router.get("/appointments/{appointment_id}", response_model=Appointment)
async def get_appointment(
    appointment_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user),
):
    """Get an appointment owned by the authenticated patient."""
    appointment = (
        await db.execute(
            select(AppointmentModel).where(
                AppointmentModel.id == appointment_id,
                AppointmentModel.patient_id == current_user.id,
            )
        )
    ).scalar_one_or_none()
    if appointment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found")
    return appointment


async def _get_owned_appointment(
    db: AsyncSession, appointment_id: int, user_id: int
) -> AppointmentModel:
    """Fetch an appointment owned by the user or raise 404."""
    appointment = (
        await db.execute(
            select(AppointmentModel).where(
                AppointmentModel.id == appointment_id,
                AppointmentModel.patient_id == user_id,
            )
        )
    ).scalar_one_or_none()
    if appointment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found")
    return appointment


@router.put("/appointments/{appointment_id}", response_model=Appointment)
async def update_appointment(
    appointment_id: int,
    payload: AppointmentUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user),
):
    """Update (reschedule / edit) an appointment owned by the authenticated patient."""
    appointment = await _get_owned_appointment(db, appointment_id, current_user.id)
    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(appointment, field, value)
    await db.commit()
    await db.refresh(appointment)
    return appointment


@router.put("/appointments/{appointment_id}/cancel", response_model=Appointment)
async def cancel_appointment(
    appointment_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user),
):
    """Cancel an appointment owned by the authenticated patient."""
    appointment = await _get_owned_appointment(db, appointment_id, current_user.id)
    appointment.status = "cancelled"
    await db.commit()
    await db.refresh(appointment)
    return appointment


@router.delete("/appointments/{appointment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_appointment(
    appointment_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user),
):
    """Permanently delete an appointment owned by the authenticated patient."""
    appointment = await _get_owned_appointment(db, appointment_id, current_user.id)
    await db.delete(appointment)
    await db.commit()


# AI Diagnostics
@router.post("/ai/diagnose")
async def diagnose_medical_file(
    file: UploadFile = File(...),
    modality: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user),
):
    """Run the LVLM diagnostic pipeline on an uploaded image or lab PDF.

    Accepts X-ray / CT / MRI images (jpg, jpeg, png, ...) or lab-report PDFs.
    Runs diagnose -> recheck -> finalise and returns a result that ALWAYS
    requires doctor review before it can drive any treatment.
    """
    raw = await file.read(settings.MAX_FILE_SIZE + 1)
    if len(raw) > settings.MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Medical file exceeds the configured size limit",
        )
    try:
        relative_path, saved_size = await _save_upload(
            db, file.filename or "upload", raw, file.content_type or "application/octet-stream"
        )
    except UploadValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    record = MedicalRecordModel(
        patient_id=current_user.id,
        record_type=(modality or "unknown").lower(),
        file_path=relative_path,
        file_metadata={
            "original_filename": file.filename or "upload",
            "content_type": file.content_type or "application/octet-stream",
            "size": saved_size,
        },
        status="pending",
    )
    db.add(record)
    await db.flush()
    result = await lvlm_service.analyze_file(
        file_bytes=raw, filename=file.filename or "upload", modality=modality
    )
    record.findings = json.dumps(result.get("final_diagnosis") or {}, sort_keys=True)
    record.confidence_score = float(result.get("confidence", 0.0) or 0.0)
    analysis_id = str(uuid.uuid4())
    db.add(
        AnalysisRunModel(
            id=analysis_id,
            patient_id=current_user.id,
            record_id=record.id,
            filename=file.filename or "upload",
            modality=(modality or "unknown").lower(),
            status="completed" if not result.get("error") else "fallback",
            result=result,
        )
    )
    await db.commit()
    result.update(
        {
            "analysisId": analysis_id,
            "recordId": record.id,
            "doctorReviewRequired": bool(result.get("doctor_review_required", True)),
        }
    )
    return result


@router.post("/ai/analyze")
async def analyze_medical_data(
    data: dict,
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user),
):
    """Analyze a previously uploaded owned record (compatibility endpoint)."""
    record_id = data.get("record_id") or data.get("recordId")
    if not record_id:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="record_id is required")
    record = (
        await db.execute(
            select(MedicalRecordModel).where(
                MedicalRecordModel.id == int(record_id),
                MedicalRecordModel.patient_id == current_user.id,
            )
        )
    ).scalar_one_or_none()
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")
    if _use_database_storage():
        stored_bytes = await database_store.read(db, Path(record.file_path).name)
        if stored_bytes is None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Stored upload is unavailable")
        result = await lvlm_service.analyze_file(
            file_bytes=stored_bytes, filename=Path(record.file_path).name, modality=record.record_type
        )
    else:
        stored_path = BASE_DIR / record.file_path
        if not stored_path.exists():
            stored_path = settings.upload_dir / Path(record.file_path).name
        if not stored_path.exists():
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Stored upload is unavailable")
        result = await lvlm_service.analyze_path(str(stored_path), modality=record.record_type)
    analysis_id = str(uuid.uuid4())
    db.add(
        AnalysisRunModel(
            id=analysis_id,
            patient_id=current_user.id,
            record_id=record.id,
            filename=Path(record.file_path).name,
            modality=record.record_type,
            status="completed" if not result.get("error") else "fallback",
            result=result,
        )
    )
    await db.commit()
    return {"analysisId": analysis_id, "recordId": record.id, "status": "completed", "result": result}


@router.get("/ai/results/{analysis_id}")
async def get_analysis_results(
    analysis_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user),
):
    """Get an analysis result only when it belongs to the authenticated patient."""
    analysis = (
        await db.execute(
            select(AnalysisRunModel).where(
                AnalysisRunModel.id == analysis_id,
                AnalysisRunModel.patient_id == current_user.id,
            )
        )
    ).scalar_one_or_none()
    if analysis is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis not found")
    return {
        "analysisId": analysis.id,
        "recordId": analysis.record_id,
        "status": analysis.status,
        "result": analysis.result,
        "createdAt": analysis.created_at,
    }


# Chat / Patient Assistant
@router.post("/chat/query")
async def chat_query(
    query: dict,
    current_user: UserModel = Depends(get_current_user),
):
    """Send a query to the Patient Assistant Agent (real LLM-backed)."""
    text = (query.get("query") or "").strip()
    if not text:
        return {"response": "Please type a question.", "sources": [], "confidence": 0.0}
    context = query.get("context") or {}
    context.setdefault("user_role", current_user.role)
    context["patient_id"] = current_user.id
    return await patient_assistant_service.answer_query(text, context)


# Escalation
@router.post("/escalation/check")
async def check_escalation(
    symptoms: dict,
    current_user: UserModel = Depends(get_current_user),
):
    """Run deterministic red-flag screening for the authenticated patient."""
    result = await escalation_service.check_escalation_triggers(symptoms)
    result["patientId"] = current_user.id
    result["disclaimer"] = (
        "This screen is not medical advice; seek emergency care for urgent symptoms."
    )
    return result


# --- Piece 1: synthetic intake + deterministic safety triage ----------------
# Synthetic cases only. No diagnosis, no prescriptions: the intake is judged
# by the versioned deterministic rules in services/safety_engine.py and
# routed to the doctor-review queue as an UNVERIFIED pre-consult summary.
#
# --- Piece 2: model draft guidance (opt-in, on request) --------------------
# POST /intake/{record_id}/model-draft asks a hosted medical-tuned model
# (services/model_guidance.py) for a short draft of general information,
# stored on the record and appended to the doctor-facing summary, labelled
# UNVERIFIED. The model never changes the safety state and is skipped for
# EMERGENCY_NOW; when it cannot be reached the draft is explicitly
# unavailable and the deterministic summary stands on its own.

INTAKE_RECORD_TYPE = "symptom_intake"
INTAKE_NO_FILE = "synthetic-intake/no-file"
INTAKE_LABELS = ["SYNTHETIC — DEMO ONLY", "UNVERIFIED — REQUIRES DOCTOR REVIEW"]

_STATE_GUIDANCE = {
    EMERGENCY_NOW: {
        "en": (
            "Seek emergency care now — call 123 (Egypt ambulance) or go to the "
            "nearest emergency department immediately. Do not wait for an appointment."
        ),
        "ar": (
            "اطلب الرعاية الطارئة الآن — اتصل بالإسعاف على الرقم 123 أو توجه فوراً "
            "إلى أقرب قسم طوارئ. لا تنتظر موعداً."
        ),
    },
    HUMAN_REVIEW_REQUIRED: {
        "en": (
            "A doctor needs to review this before any next step. You will be "
            "contacted after the review; if your symptoms get worse, seek "
            "emergency care."
        ),
        "ar": (
            "يحتاج طبيب إلى مراجعة هذا قبل أي خطوة تالية. سيتم التواصل معك بعد "
            "المراجعة؛ وإذا ساءت الأعراض فاطلب الرعاية الطارئة."
        ),
    },
    LOW_RISK_INFORMATION_ONLY: {
        "en": (
            "No red flag matched in what you reported. This is information only, "
            "not a diagnosis — a doctor still reviews it. Seek care promptly if "
            "your symptoms get worse."
        ),
        "ar": (
            "لم يظهر أي علامة خطر فيما ذكرته. هذه معلومات فقط وليست تشخيصاً — "
            "وسيراجعها طبيب أيضاً. اطلب الرعاية فوراً إذا ساءت الأعراض."
        ),
    },
    INSUFFICIENT_DATA: {
        "en": (
            "There was not enough detail to assess this. Please add the onset, "
            "severity, vital signs or notes and submit again."
        ),
        "ar": (
            "لا توجد تفاصيل كافية لتقييم هذا. من فضلك أضف وقت بداية الأعراض أو "
            "شدتها أو العلامات الحيوية أو ملاحظات ثم أعد الإرسال."
        ),
    },
    MODEL_UNAVAILABLE: {
        "en": (
            "The safety check could not run. A doctor will review your intake "
            "directly; if you feel this is urgent, seek emergency care now."
        ),
        "ar": (
            "تعذر تشغيل فحص السلامة. سيراجع طبيب ما أدخلته مباشرة؛ وإذا شعرت أن "
            "الحالة عاجلة فاطلب الرعاية الطارئة الآن."
        ),
    },
}

_STATE_ACTIONS = {
    EMERGENCY_NOW: (
        "Direct the patient to emergency services immediately (call 123 in Egypt "
        "or go to the nearest emergency department). Do NOT place in an "
        "appointment queue."
    ),
    HUMAN_REVIEW_REQUIRED: (
        "Clinician review required before any next step; prioritise review of "
        "this intake."
    ),
    LOW_RISK_INFORMATION_ONLY: (
        "Routine clinician review; self-care information may be shared. Advise "
        "the patient to seek care promptly if symptoms worsen."
    ),
    INSUFFICIENT_DATA: (
        "Ask the patient to complete onset, severity, vital signs or notes; no "
        "assessment is possible yet."
    ),
    MODEL_UNAVAILABLE: (
        "Engine unavailable — review the raw patient-reported intake directly; "
        "do not rely on any automated result."
    ),
}


def _build_intake_summary(
    *,
    record_id: int,
    intake: dict,
    assessment: dict,
    state: str,
    prior_records: list,
) -> str:
    """Clinician-readable pre-consult summary (English, doctor-facing).

    Reports only what the patient supplied plus what already exists on file.
    Never invents a diagnosis, a finding, or a record.
    """
    lines = [
        "SYNTHETIC — DEMO ONLY · UNVERIFIED — REQUIRES DOCTOR REVIEW",
        f"Pre-consult summary — deterministic safety triage "
        f"v{assessment.get('engineVersion', '?')} (no model, no LLM confidence)",
        "",
        f"Safety state: {state}",
    ]
    matched = assessment.get("matchedRules") or []
    if matched:
        lines.append(
            "Matched rules: "
            + "; ".join(f"{r['id']} — {r['labelEn']}" for r in matched)
        )
    else:
        lines.append("Matched rules: none")
    lines.append("")
    lines.append("Patient-reported symptoms:")
    symptoms = intake.get("symptoms") or []
    if symptoms:
        for symptom in symptoms:
            onset = symptom.get("onsetDays")
            severity = symptom.get("severity")
            lines.append(
                f"- {symptom.get('name')}"
                + (f" (onset {onset:g} days ago" if onset is not None else " (onset unknown")
                + (f", severity {severity}/10)" if severity is not None else ", severity not rated)")
            )
    else:
        lines.append("- none reported")
    vitals = {k: v for k, v in (intake.get("vitals") or {}).items() if v is not None}
    lines.append("")
    lines.append(
        "Vitals reported: "
        + (", ".join(f"{k}={v}" for k, v in vitals.items()) if vitals else "none")
    )
    risk_factors = intake.get("riskFactors") or []
    lines.append(
        "Risk factors: " + (", ".join(risk_factors) if risk_factors else "none reported")
    )
    notes = (intake.get("notes") or "").strip()
    lines.append(f"Patient notes: {notes}" if notes else "Patient notes: none")
    lines.append("")
    if prior_records:
        lines.append(
            "Sources — records already on file (synthetic seed data): "
            + "; ".join(
                f"{r.record_type} ({r.created_at.date().isoformat() if r.created_at else 'undated'})"
                for r in prior_records
            )
        )
    else:
        lines.append("Sources — patient-reported intake only; no prior records on file.")
    lines.append("Sources — assessment: " + "; ".join(assessment.get("sources") or []))
    uncertainty = assessment.get("uncertainty") or []
    if uncertainty:
        lines.append("Uncertainty: " + "; ".join(uncertainty))
    lines.append("")
    lines.append(f"Proposed actions (for clinician decision, not orders): {_STATE_ACTIONS[state]}")
    lines.append(
        f"Audit: intake record #{record_id}, engine v{assessment.get('engineVersion', '?')}, "
        f"state {state}. This summary is unverified until a doctor reviews it."
    )
    return "\n".join(lines)


_DRAFT_SECTION_START = "--- AI DRAFT GUIDANCE (UNVERIFIED — REQUIRES DOCTOR REVIEW) ---"
_DRAFT_SECTION_END = "--- END AI DRAFT ---"


def _with_model_draft_section(summary: str, draft: dict) -> str:
    """Append (or replace) the labelled model-draft section of a summary.

    Only a successful draft is written into the doctor-facing text; an
    unavailable or skipped draft lives only in the record metadata, so the
    deterministic summary is never diluted by a failure note.
    """
    text = summary or ""
    start = text.find(_DRAFT_SECTION_START)
    if start != -1:
        end = text.find(_DRAFT_SECTION_END, start)
        cut = (end + len(_DRAFT_SECTION_END)) if end != -1 else len(text)
        text = text[:start].rstrip() + text[cut:]
        text = text.rstrip()
    if draft.get("status") != "ok" or not (draft.get("text") or "").strip():
        return text
    section = (
        f"\n\n{_DRAFT_SECTION_START}\n"
        f"Model: {draft.get('model', '?')} (draft only — general information, "
        f"not a diagnosis, not a treatment decision)\n"
        f"{draft['text'].strip()}\n"
        f"{_DRAFT_SECTION_END}"
    )
    return (text.rstrip() + section) if text.strip() else section.lstrip("\n")


def _intake_to_dict(payload: IntakeCreate) -> dict:
    """Normalise a validated intake payload to plain JSON-ready data."""
    return {
        "symptoms": [
            {
                "key": s.key,
                "name": s.name,
                "onsetDays": s.onset_days,
                "severity": s.severity,
            }
            for s in payload.symptoms
        ],
        "vitals": {
            k: v
            for k, v in payload.vitals.model_dump().items()
            if v is not None
        },
        "riskFactors": list(payload.risk_factors),
        "notes": payload.notes,
        "language": payload.language,
    }


@router.post("/intake", status_code=status.HTTP_201_CREATED)
async def submit_intake(
    payload: IntakeCreate,
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user),
):
    """Submit a structured symptom/HPI intake (synthetic cases only).

    Judged by the deterministic Safety Engine v1 and stored as a pending
    ``symptom_intake`` record so it appears in the doctor-review queue.
    No diagnosis is produced; the summary is explicitly unverified.
    """
    intake = _intake_to_dict(payload)
    try:
        assessment = safety_assess(
            symptoms=intake["symptoms"],
            vitals=intake["vitals"],
            risk_factors=intake["riskFactors"],
            notes=intake["notes"],
        ).to_dict()
    except SafetyEngineError as exc:
        # Fail-closed: the intake is still recorded, with an explicit
        # MODEL_UNAVAILABLE state — never a reassuring answer.
        assessment = unavailable_assessment(str(exc)).to_dict()
    state = assessment["state"]

    prior_records = (
        await db.execute(
            select(MedicalRecordModel)
            .where(
                MedicalRecordModel.patient_id == current_user.id,
                MedicalRecordModel.record_type != INTAKE_RECORD_TYPE,
            )
            .order_by(MedicalRecordModel.created_at.desc())
        )
    ).scalars().all()

    record = MedicalRecordModel(
        patient_id=current_user.id,
        record_type=INTAKE_RECORD_TYPE,
        file_path=INTAKE_NO_FILE,
        file_metadata={
            "synthetic": True,
            "labels": INTAKE_LABELS,
            "intake": intake,
            "safety": assessment,
        },
        findings=None,  # filled below, once the record id exists
        diagnosis=None,  # never a diagnosis from intake
        status="pending",
    )
    db.add(record)
    await db.flush()
    record.findings = _build_intake_summary(
        record_id=record.id,
        intake=intake,
        assessment=assessment,
        state=state,
        prior_records=prior_records,
    )
    await db.commit()
    await db.refresh(record)

    guidance = _STATE_GUIDANCE[state]
    return {
        "recordId": record.id,
        "state": state,
        "engineVersion": assessment["engineVersion"],
        "matchedRules": assessment["matchedRules"],
        "guidance": guidance,
        "emergency": state == EMERGENCY_NOW,
        "emergencyGuidance": (
            {
                "en": "Call 123 now (Egypt ambulance) or go to the nearest emergency "
                      "department. Do not drive yourself.",
                "ar": "اتصل بالرقم 123 الآن (الإسعاف) أو توجه إلى أقرب قسم طوارئ. "
                      "لا تقد السيارة بنفسك.",
            }
            if state == EMERGENCY_NOW
            else None
        ),
        "summary": record.findings,
        "labels": INTAKE_LABELS,
        "modelDraft": {"status": "not_requested"},
        "intake": intake,
        "createdAt": record.created_at,
    }


@router.get("/intake", response_model=List[MedicalRecord])
async def list_intakes(
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user),
):
    """List the authenticated patient's own synthetic intakes (newest first)."""
    result = await db.execute(
        select(MedicalRecordModel)
        .where(
            MedicalRecordModel.patient_id == current_user.id,
            MedicalRecordModel.record_type == INTAKE_RECORD_TYPE,
        )
        .order_by(MedicalRecordModel.created_at.desc())
    )
    return result.scalars().all()


@router.get("/intake/{record_id}")
async def get_intake(
    record_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user),
):
    """Retrieve one of the authenticated patient's own intakes, with its
    stored safety assessment. Other patients' intakes return 404."""
    record = (
        await db.execute(
            select(MedicalRecordModel).where(
                MedicalRecordModel.id == record_id,
                MedicalRecordModel.patient_id == current_user.id,
                MedicalRecordModel.record_type == INTAKE_RECORD_TYPE,
            )
        )
    ).scalar_one_or_none()
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Intake not found")
    metadata = dict(record.file_metadata or {})
    return {
        "recordId": record.id,
        "state": (metadata.get("safety") or {}).get("state"),
        "engineVersion": (metadata.get("safety") or {}).get("engineVersion"),
        "matchedRules": (metadata.get("safety") or {}).get("matchedRules", []),
        "guidance": _STATE_GUIDANCE.get(
            (metadata.get("safety") or {}).get("state"), _STATE_GUIDANCE[INSUFFICIENT_DATA]
        ),
        "emergency": (metadata.get("safety") or {}).get("state") == EMERGENCY_NOW,
        "summary": record.findings,
        "labels": metadata.get("labels", INTAKE_LABELS),
        "modelDraft": metadata.get("modelDraft", {"status": "not_requested"}),
        "intake": metadata.get("intake", {}),
        "status": record.status,
        "doctorReviewed": record.doctor_reviewed,
        "createdAt": record.created_at,
    }


@router.post("/intake/{record_id}/model-draft")
async def request_model_draft(
    record_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UserModel = Depends(get_current_user),
):
    """Request an AI draft of general information for a synthetic intake.

    Piece 2. The owning patient or a doctor may request it; anyone else gets
    404 (no existence leak). The deterministic safety state is never
    re-judged or changed here — the draft is appended to the doctor-facing
    summary as explicitly UNVERIFIED text, or recorded as unavailable when
    the model cannot be reached. EMERGENCY_NOW intakes skip the model
    entirely: emergency guidance already given is the only correct output.
    """
    record = (
        await db.execute(
            select(MedicalRecordModel).where(
                MedicalRecordModel.id == record_id,
                MedicalRecordModel.record_type == INTAKE_RECORD_TYPE,
            )
        )
    ).scalar_one_or_none()
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Intake not found")
    if current_user.role not in ("doctor", "admin") and record.patient_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Intake not found")

    metadata = dict(record.file_metadata or {})
    intake = metadata.get("intake") or {}
    safety = metadata.get("safety") or {}
    state = safety.get("state")

    if state == EMERGENCY_NOW:
        draft: dict = {
            "status": "skipped",
            "model": None,
            "text": None,
            "reason": "emergency_state",
        }
    else:
        draft = await get_model_guidance_service().generate_draft(
            intake=intake,
            state=state,
            matched_rules=safety.get("matchedRules") or [],
            language=intake.get("language") or "en",
        )

    metadata["modelDraft"] = draft
    record.file_metadata = metadata
    record.findings = _with_model_draft_section(record.findings or "", draft)
    await db.commit()
    await db.refresh(record)
    return {
        "recordId": record.id,
        "state": state,
        "modelDraft": draft,
        "summary": record.findings,
        "labels": metadata.get("labels", INTAKE_LABELS),
    }
