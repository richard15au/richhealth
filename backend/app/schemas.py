from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


class Orm(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class PatientCreate(BaseModel):
    full_name: str
    email: str
    phone: str = ""


class PatientRegister(BaseModel):
    date_of_birth: date | None = None
    allergies: str | None = None
    profile: dict = Field(default_factory=dict)  # gender, address, insurance, ...


class PatientOut(Orm):
    id: int
    full_name: str
    email: str
    phone: str
    date_of_birth: date | None
    allergies: str | None
    profile_json: dict
    created_at: datetime


class DoctorOut(Orm):
    id: int
    full_name: str
    specialty: str
    bio: str
    available_days_json: list
    clinic_location: str


class AppointmentCreate(BaseModel):
    patient_id: int
    doctor_name: str | None = None
    doctor_id: int | None = None
    scheduled_at: datetime
    reason: str = ""
    notes: str | None = None


class AppointmentUpdate(BaseModel):
    status: str | None = None
    doctor_name: str | None = None
    scheduled_at: datetime | None = None
    reason: str | None = None
    notes: str | None = None
    cancellation_reason: str | None = None


class AppointmentOut(Orm):
    id: int
    patient_id: int
    doctor_id: int
    scheduled_at: datetime
    reason: str
    status: str
    notes: str | None
    cancellation_reason: str | None
    created_at: datetime
    patient: PatientOut
    doctor: DoctorOut


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    session_id: int | None = None
    patient_id: int | None = None
