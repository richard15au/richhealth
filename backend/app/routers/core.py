"""Patients, doctors and appointments REST endpoints (used by the Next.js frontend)."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..db import get_session
from ..models import Appointment, AppointmentStatus, Doctor, Patient
from ..schemas import (
    AppointmentCreate,
    AppointmentOut,
    AppointmentUpdate,
    DoctorOut,
    PatientCreate,
    PatientOut,
    PatientRegister,
)

router = APIRouter(prefix="/api")


@router.post("/patients", response_model=PatientOut)
async def upsert_patient(body: PatientCreate, s: AsyncSession = Depends(get_session)):
    p = (await s.execute(select(Patient).where(Patient.email == body.email))).scalar_one_or_none()
    if p is None:
        p = Patient(full_name=body.full_name, email=body.email, phone=body.phone, profile_json={})
        s.add(p)
        await s.commit()
        await s.refresh(p)
    return p


@router.get("/patients/{patient_id}", response_model=PatientOut)
async def get_patient(patient_id: int, s: AsyncSession = Depends(get_session)):
    p = await s.get(Patient, patient_id)
    if not p:
        raise HTTPException(404, "Patient not found")
    return p


@router.put("/patients/{patient_id}/register", response_model=PatientOut)
async def register_patient(patient_id: int, body: PatientRegister, s: AsyncSession = Depends(get_session)):
    p = await s.get(Patient, patient_id)
    if not p:
        raise HTTPException(404, "Patient not found")
    p.date_of_birth = body.date_of_birth
    p.allergies = body.allergies
    p.profile_json = body.profile
    await s.commit()
    return p


@router.get("/doctors", response_model=list[DoctorOut])
async def list_doctors(specialty: str | None = None, s: AsyncSession = Depends(get_session)):
    q = select(Doctor).order_by(Doctor.id)
    if specialty:
        q = q.where(Doctor.specialty.ilike(f"%{specialty}%"))
    return (await s.execute(q)).scalars().all()


async def _doctor_id(s: AsyncSession, name: str | None, doctor_id: int | None) -> int:
    if doctor_id:
        return doctor_id
    clean = (name or "").removeprefix("Dr. ").strip()
    d = (await s.execute(select(Doctor).where(Doctor.full_name == clean))).scalar_one_or_none()
    if not d:
        raise HTTPException(422, f"Unknown doctor: {name}")
    return d.id


@router.get("/appointments", response_model=list[AppointmentOut])
async def list_appointments(patient_id: int | None = None, s: AsyncSession = Depends(get_session)):
    q = select(Appointment).order_by(Appointment.created_at.desc())
    if patient_id:
        q = q.where(Appointment.patient_id == patient_id)
    return (await s.execute(q)).unique().scalars().all()


@router.get("/appointments/{appt_id}", response_model=AppointmentOut)
async def get_appointment(appt_id: int, s: AsyncSession = Depends(get_session)):
    a = await s.get(Appointment, appt_id)
    if not a:
        raise HTTPException(404, "Appointment not found")
    return a


@router.post("/appointments", response_model=AppointmentOut)
async def create_appointment(body: AppointmentCreate, s: AsyncSession = Depends(get_session)):
    if not await s.get(Patient, body.patient_id):
        raise HTTPException(404, "Patient not found")
    a = Appointment(
        patient_id=body.patient_id, doctor_id=await _doctor_id(s, body.doctor_name, body.doctor_id),
        scheduled_at=body.scheduled_at, reason=body.reason, notes=body.notes,
    )
    s.add(a)
    await s.commit()
    await s.refresh(a)
    return a


@router.patch("/appointments/{appt_id}", response_model=AppointmentOut)
async def update_appointment(appt_id: int, body: AppointmentUpdate, s: AsyncSession = Depends(get_session)):
    a = await s.get(Appointment, appt_id)
    if not a:
        raise HTTPException(404, "Appointment not found")
    data = body.model_dump(exclude_unset=True)
    if "status" in data:
        try:
            a.status = AppointmentStatus(data["status"])
        except ValueError:
            raise HTTPException(422, "Invalid status") from None
    if data.get("doctor_name"):
        a.doctor_id = await _doctor_id(s, data["doctor_name"], None)
    for f in ("scheduled_at", "reason", "notes", "cancellation_reason"):
        if f in data:
            setattr(a, f, data[f])
    await s.commit()
    await s.refresh(a)
    return a
