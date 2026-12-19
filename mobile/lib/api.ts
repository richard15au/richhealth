export const API_URL = (process.env.EXPO_PUBLIC_API_URL || "http://localhost:8000").replace(/\/$/, "");

export interface Patient {
  id: number;
  full_name: string;
  email: string;
  phone: string;
  date_of_birth: string | null;
  allergies: string | null;
}

export interface Doctor {
  id: number;
  full_name: string;
  specialty: string;
  bio: string;
  available_days_json: string[];
  clinic_location: string;
}

export interface Appointment {
  id: number;
  patient_id: number;
  doctor_id: number;
  scheduled_at: string;
  reason: string;
  status: "pending" | "confirmed" | "cancelled" | "completed";
  notes: string | null;
  cancellation_reason: string | null;
  doctor: Doctor;
}

export interface DocumentAnalysis {
  document_type: "lab_report" | "prescription";
  metrics: { name: string; value: string; unit: string; reference_range: string; flag: string }[];
  medications: { name: string; strength: string; dosage_schedule: string; duration: string }[];
  questions_for_doctor: string[];
  plain_summary: string;
}

export type ChatEvent =
  | { type: "text"; text: string }
  | { type: "emergency" }
  | { type: "tool"; name: string }
  | { type: "sources"; sources: string[] }
  | { type: "error"; text: string }
  | { type: "done"; session_id: number };

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...(init?.headers || {}) },
  });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const err = await res.json();
      detail = err.detail || detail;
    } catch {
      // keep statusText
    }
    throw new Error(detail || `HTTP ${res.status}`);
  }
  return res.json() as Promise<T>;
}

export const upsertPatient = (body: { full_name: string; email: string; phone: string }) =>
  request<Patient>("/api/patients", { method: "POST", body: JSON.stringify(body) });

export const getDoctors = (specialty?: string) =>
  request<Doctor[]>(`/api/doctors${specialty ? `?specialty=${encodeURIComponent(specialty)}` : ""}`);

export const getAppointments = (patientId: number) =>
  request<Appointment[]>(`/api/appointments?patient_id=${patientId}`);

export const createAppointment = (body: {
  patient_id: number;
  doctor_id: number;
  scheduled_at: string;
  reason: string;
  notes?: string;
}) => request<Appointment>("/api/appointments", { method: "POST", body: JSON.stringify(body) });

export const cancelAppointment = (id: number) =>
  request<Appointment>(`/api/appointments/${id}`, {
    method: "PATCH",
    body: JSON.stringify({ status: "cancelled", cancellation_reason: "Cancelled via mobile app" }),
  });

export async function analyzeDocument(
  file: { uri: string; name: string; mimeType: string },
  patientId?: number
): Promise<DocumentAnalysis> {
  const form = new FormData();
  form.append("file", { uri: file.uri, name: file.name, type: file.mimeType } as unknown as Blob);
  if (patientId != null) form.append("patient_id", String(patientId));

  const res = await fetch(`${API_URL}/api/documents/analyze`, { method: "POST", body: form });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const err = await res.json();
      detail = err.detail || detail;
    } catch {
      // keep statusText
    }
    throw new Error(detail || `HTTP ${res.status}`);
  }
  return res.json() as Promise<DocumentAnalysis>;
}

/**
 * Streams SSE events from POST /api/chat using XMLHttpRequest.onprogress so it
 * works identically on Android, iOS, and Web without relying on ReadableStream.
 */
export function streamChat(
  body: { message: string; session_id: number | null; patient_id: number | null },
  onEvent: (ev: ChatEvent) => void
): Promise<void> {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    let seen = 0;
    let buffer = "";

    const flush = (chunk: string) => {
      buffer += chunk;
      const parts = buffer.split("\n\n");
      buffer = parts.pop() || "";
      for (const part of parts) {
        if (!part.startsWith("data: ")) continue;
        try {
          onEvent(JSON.parse(part.slice(6)) as ChatEvent);
        } catch {
          // ignore malformed partial frame
        }
      }
    };

    xhr.open("POST", `${API_URL}/api/chat`);
    xhr.setRequestHeader("Content-Type", "application/json");
    xhr.onprogress = () => {
      const next = xhr.responseText.slice(seen);
      seen = xhr.responseText.length;
      if (next) flush(next);
    };
    xhr.onload = () => {
      const rest = xhr.responseText.slice(seen);
      if (rest) flush(rest);
      if (xhr.status >= 200 && xhr.status < 300) resolve();
      else reject(new Error(`HTTP ${xhr.status}`));
    };
    xhr.onerror = () => reject(new Error("Network error reaching RichHealth API"));
    xhr.send(JSON.stringify(body));
  });
}
