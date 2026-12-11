"use client";

import { useState } from "react";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

type Analysis = {
  document_type: string;
  metrics: { name: string; value: string; unit: string; reference_range: string; flag: string }[];
  medications: { name: string; strength: string; dosage_schedule: string; duration: string }[];
  questions_for_doctor: string[];
  plain_summary: string;
};

const flagColor: Record<string, string> = { high: "text-red-500", low: "text-yellow-500", normal: "text-green-500" };

export default function DocumentExplainer({ patientId }: { patientId: string }) {
  const [result, setResult] = useState<Analysis | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function upload(file?: File) {
    if (!file) return;
    setBusy(true);
    setError("");
    setResult(null);
    const form = new FormData();
    form.append("file", file);
    form.append("patient_id", patientId);
    try {
      const res = await fetch(`${API}/api/documents/analyze`, { method: "POST", body: form });
      if (!res.ok) throw new Error((await res.json()).detail || res.statusText);
      setResult(await res.json());
    } catch (e: any) {
      setError(e.message);
    }
    setBusy(false);
  }

  return (
    <div className="space-y-6">
      <label className="block cursor-pointer rounded-xl border border-dashed border-dark-500 p-8 text-center">
        <input type="file" hidden accept="application/pdf,image/png,image/jpeg" onChange={(e) => upload(e.target.files?.[0])} />
        {busy ? "Analyzing…" : "Upload a sample lab report (PDF) or prescription (PNG/JPG)"}
      </label>
      <p className="text-12-regular text-dark-600">Use synthetic sample documents only. Not medical advice.</p>
      {error && <p className="text-red-500">{error}</p>}
      {result && (
        <div className="grid gap-4 md:grid-cols-2">
          <section className="rounded-xl bg-dark-400 p-4 md:col-span-2">
            <h3 className="text-18-bold">Summary</h3>
            <p className="mt-2">{result.plain_summary}</p>
          </section>
          {result.metrics.map((m) => (
            <section key={m.name} className="rounded-xl bg-dark-400 p-4">
              <p className="text-14-medium text-dark-700">{m.name}</p>
              <p className={`text-24-bold ${flagColor[m.flag] || ""}`}>{m.value} {m.unit}</p>
              <p className="text-12-regular text-dark-600">Reference: {m.reference_range || "n/a"} · {m.flag}</p>
            </section>
          ))}
          {result.medications.map((m) => (
            <section key={m.name} className="rounded-xl bg-dark-400 p-4">
              <p className="text-18-bold">{m.name} {m.strength}</p>
              <p>{m.dosage_schedule}</p>
              <p className="text-12-regular text-dark-600">{m.duration}</p>
            </section>
          ))}
          {result.questions_for_doctor.length > 0 && (
            <section className="rounded-xl bg-dark-400 p-4 md:col-span-2">
              <h3 className="text-18-bold">Questions to ask your doctor</h3>
              <ul className="mt-2 list-disc pl-5">{result.questions_for_doctor.map((q) => <li key={q}>{q}</li>)}</ul>
            </section>
          )}
        </div>
      )}
    </div>
  );
}
