"""Gemini tools backed by real Postgres actions. patient_id is enforced server-side."""
from datetime import datetime, timedelta, timezone

from google.genai import types
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import Appointment, AppointmentStatus, Doctor

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def _S(t, desc="", **kw):
    return types.Schema(type=t, description=desc, **kw)


DECLARATIONS = types.Tool(
    function_declarations=[
        types.FunctionDeclaration(
            name="find_doctors",
            description="Search RichHealth doctors by specialty and/or weekday availability.",
            parameters=_S("OBJECT", properties={
                "specialty": _S("STRING", "e.g. Dermatology, Cardiology, General Practice, Pediatrics"),
                "day_of_week": _S("STRING", "Mon, Tue, Wed, Thu, Fri, Sat or Sun"),
            }),
        ),
        types.FunctionDeclaration(
            name="get_my_appointments",
            description="List the current patient's upcoming and past appointments.",
            parameters=_S("OBJECT", properties={"patient_id": _S("INTEGER", "Patient id")}),
        ),
        types.FunctionDeclaration(
            name="book_appointment",
            description="Book an appointment with a doctor at an ISO-8601 datetime.",
            parameters=_S("OBJECT", properties={
                "patient_id": _S("INTEGER"), "doctor_id": _S("INTEGER"),
                "datetime_iso": _S("STRING", "e.g. 2026-12-15T10:00:00+11:00"),
                "reason": _S("STRING"),
            }, required=["doctor_id", "datetime_iso", "reason"]),
        ),
        types.FunctionDeclaration(
            name="cancel_appointment",
            description="Cancel one of the current patient's appointments.",
            parameters=_S("OBJECT", properties={
                "appointment_id": _S("INTEGER"), "patient_id": _S("INTEGER"),
            }, required=["appointment_id"]),
        ),
    ]
)

OPENAI_TOOLS: list[dict] = [
    {
        "type": "function",
        "function": {
            "name": "find_doctors",
            "description": "Search RichHealth doctors by specialty and/or weekday availability.",
            "parameters": {
                "type": "object",
                "properties": {
                    "specialty": {"type": "string", "description": "e.g. Dermatology, Cardiology, General Practice, Pediatrics"},
                    "day_of_week": {"type": "string", "description": "Mon, Tue, Wed, Thu, Fri, Sat or Sun"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_my_appointments",
            "description": "List the current patient's upcoming and past appointments.",
            "parameters": {"type": "object", "properties": {"patient_id": {"type": "integer"}}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "book_appointment",
            "description": "Book an appointment with a doctor at an ISO-8601 datetime.",
            "parameters": {
                "type": "object",
                "properties": {
                    "patient_id": {"type": "integer"},
                    "doctor_id": {"type": "integer"},
                    "datetime_iso": {"type": "string", "description": "e.g. 2026-12-15T10:00:00+11:00"},
                    "reason": {"type": "string"},
                },
                "required": ["doctor_id", "datetime_iso", "reason"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "cancel_appointment",
            "description": "Cancel one of the current patient's appointments.",
            "parameters": {
                "type": "object",
                "properties": {
                    "appointment_id": {"type": "integer"},
                    "patient_id": {"type": "integer"},
                },
                "required": ["appointment_id"],
            },
        },
    },
]


def _appt(a: Appointment) -> dict:
    return {"appointment_id": a.id, "doctor": a.doctor.full_name, "specialty": a.doctor.specialty,
            "scheduled_at": a.scheduled_at.isoformat(), "reason": a.reason, "status": a.status.value}


async def find_doctors(s: AsyncSession, specialty: str = "", day_of_week: str = "") -> dict:
    docs = (await s.execute(select(Doctor))).scalars().all()
    day = day_of_week[:3].title()
    out = [
        {"doctor_id": d.id, "name": d.full_name, "specialty": d.specialty,
         "available_days": d.available_days_json, "location": d.clinic_location}
        for d in docs
        if (not specialty or specialty.lower() in d.specialty.lower())
        and (not day or day in d.available_days_json)
    ]
    return {"doctors": out}


async def get_my_appointments(s: AsyncSession, patient_id: int) -> dict:
    rows = (await s.execute(
        select(Appointment).where(Appointment.patient_id == patient_id).order_by(Appointment.scheduled_at)
    )).unique().scalars().all()
    now = datetime.now(timezone.utc)
    return {"upcoming": [_appt(a) for a in rows if a.scheduled_at >= now and a.status != AppointmentStatus.cancelled],
            "past_or_cancelled": [_appt(a) for a in rows if a.scheduled_at < now or a.status == AppointmentStatus.cancelled]}


async def book_appointment(s: AsyncSession, patient_id: int, doctor_id: int, datetime_iso: str, reason: str) -> dict:
    try:
        when = datetime.fromisoformat(datetime_iso)
    except ValueError:
        return {"error": "Invalid datetime; use ISO-8601."}
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    if when <= datetime.now(timezone.utc):
        return {"error": "Appointment must be in the future."}
    doc = await s.get(Doctor, doctor_id)
    if not doc:
        return {"error": f"No doctor with id {doctor_id}."}
    if DAYS[when.weekday()] not in doc.available_days_json:
        return {"error": f"{doc.full_name} is not available on {DAYS[when.weekday()]}. Available: {doc.available_days_json}"}
    clash = (await s.execute(select(Appointment).where(
        Appointment.doctor_id == doctor_id,
        Appointment.status.in_([AppointmentStatus.pending, AppointmentStatus.confirmed]),
        Appointment.scheduled_at > when - timedelta(minutes=30),
        Appointment.scheduled_at < when + timedelta(minutes=30),
    ))).unique().first()
    if clash:
        return {"error": "That time slot is already taken."}
    a = Appointment(patient_id=patient_id, doctor_id=doctor_id, scheduled_at=when, reason=reason)
    s.add(a)
    await s.commit()
    await s.refresh(a)
    return {"booked": _appt(a)}


async def cancel_appointment(s: AsyncSession, patient_id: int, appointment_id: int) -> dict:
    a = await s.get(Appointment, appointment_id)
    if not a or a.patient_id != patient_id:  # never reveal other patients' appointments
        return {"error": "Appointment not found for this patient."}
    if a.status in (AppointmentStatus.cancelled, AppointmentStatus.completed):
        return {"error": f"Appointment is already {a.status.value}."}
    a.status = AppointmentStatus.cancelled
    a.cancellation_reason = "Cancelled via RichHealth Assistant"
    await s.commit()
    return {"cancelled": _appt(a)}


async def dispatch(s: AsyncSession, patient_id: int | None, name: str, args: dict) -> dict:
    """Execute a tool call. The model-supplied patient_id is ignored in favour of the session's."""
    if name == "find_doctors":
        return await find_doctors(s, args.get("specialty", ""), args.get("day_of_week", ""))
    if patient_id is None:
        return {"error": "Patient is not identified. Ask them to register / sign in first."}
    try:
        if name == "get_my_appointments":
            return await get_my_appointments(s, patient_id)
        if name == "book_appointment":
            return await book_appointment(s, patient_id, int(args["doctor_id"]), str(args["datetime_iso"]), str(args.get("reason", "")))
        if name == "cancel_appointment":
            return await cancel_appointment(s, patient_id, int(args["appointment_id"]))
    except (KeyError, TypeError, ValueError) as e:
        return {"error": f"Bad arguments: {e}"}
    return {"error": f"Unknown tool {name}"}
