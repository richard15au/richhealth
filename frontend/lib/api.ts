// Thin client + mappers between the RichHealth FastAPI backend and the UI's data shapes.
export const API_URL = process.env.API_URL || "http://localhost:8000";

export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, {
    cache: "no-store",
    ...init,
    headers: { "Content-Type": "application/json", ...(init?.headers || {}) },
  });
  if (!res.ok) throw new Error(`API ${res.status} ${path}: ${await res.text()}`);
  return res.json() as Promise<T>;
}

const toUiStatus = (s: string): Status => (s === "confirmed" || s === "completed" ? "scheduled" : (s as Status));
export const toApiStatus = (s: string) => (s === "scheduled" ? "confirmed" : s);

export function mapPatient(p: any) {
  const profile = p.profile_json || {};
  return {
    $id: String(p.id),
    userId: String(p.id),
    name: p.full_name,
    email: p.email,
    phone: p.phone,
    birthDate: p.date_of_birth,
    allergies: p.allergies,
    registered: Object.keys(profile).length > 0,
    ...profile,
  };
}

export function mapAppointment(a: any) {
  return {
    $id: String(a.id),
    patient: mapPatient(a.patient),
    userId: String(a.patient_id),
    schedule: a.scheduled_at,
    status: toUiStatus(a.status),
    primaryPhysician: a.doctor.full_name,
    reason: a.reason,
    note: a.notes,
    cancellationReason: a.cancellation_reason,
  };
}
