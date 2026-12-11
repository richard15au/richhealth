"""Synthetic seed data. Run: python -m app.seed [--rag]  (--rag also embeds clinic docs)"""
import asyncio
import sys
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import func, select

from .ai import rag
from .db import SessionLocal
from .models import Appointment, AppointmentStatus, Doctor, Patient

WEEK = ["Mon", "Tue", "Wed", "Thu", "Fri"]
DOCTORS = [
    ("John Green", "General Practice", "Family doctor focused on preventive care.", WEEK),
    ("Leila Cameron", "Cardiology", "Heart health, blood pressure and cholesterol.", ["Mon", "Wed", "Fri"]),
    ("David Livingston", "Pediatrics", "Child and adolescent health.", ["Tue", "Thu", "Sat"]),
    ("Evan Peter", "Dermatology", "Skin, hair and nail conditions.", ["Mon", "Tue", "Thu"]),
    ("Jane Powell", "Orthopedics", "Bones, joints and sports injuries.", ["Wed", "Thu", "Fri"]),
    ("Alex Ramirez", "Neurology", "Headaches, nerves and sleep.", ["Tue", "Wed", "Fri"]),
]
PATIENTS = [
    ("Sam Example", "sam@example.test", "0400 000 001", date(1988, 4, 12), "Penicillin"),
    ("Priya Sample", "priya@example.test", "0400 000 002", date(1995, 9, 3), None),
    ("Alex Demo", "alex@example.test", "0400 000 003", date(1972, 1, 25), "Latex"),
]


async def seed(with_rag: bool = False) -> None:
    async with SessionLocal() as s:
        if (await s.execute(select(func.count(Doctor.id)))).scalar() == 0:
            s.add_all(Doctor(full_name=n, specialty=sp, bio=b, available_days_json=d,
                             clinic_location="RichHealth Clinic, 1 Example St") for n, sp, b, d in DOCTORS)
            s.add_all(Patient(full_name=n, email=e, phone=p, date_of_birth=dob, allergies=a, profile_json={})
                      for n, e, p, dob, a in PATIENTS)
            await s.commit()
            base = datetime.now(timezone.utc).replace(hour=10, minute=0, second=0, microsecond=0)
            for i, (pid, did, days, status, why) in enumerate([
                (1, 1, 2, AppointmentStatus.confirmed, "Annual check-up"),
                (2, 4, 3, AppointmentStatus.pending, "Skin rash on arm"),
                (3, 2, 5, AppointmentStatus.confirmed, "Blood pressure review"),
                (1, 3, -10, AppointmentStatus.completed, "Child vaccination"),
                (2, 1, 7, AppointmentStatus.cancelled, "Flu symptoms"),
            ]):
                s.add(Appointment(patient_id=pid, doctor_id=did, scheduled_at=base + timedelta(days=days, hours=i),
                                  reason=why, status=status))
            await s.commit()
            print("seeded doctors, patients, appointments")
        if with_rag:
            print("embedded chunks:", await rag.ingest(s))


if __name__ == "__main__":
    asyncio.run(seed("--rag" in sys.argv))
