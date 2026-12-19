import { router } from "expo-router";
import { useEffect, useState } from "react";
import { ActivityIndicator, Pressable, ScrollView, StyleSheet, Text, TextInput, View } from "react-native";

import { createAppointment, Doctor, getDoctors } from "@/lib/api";
import { useSession } from "@/lib/session";
import { colors } from "@/lib/theme";

function nextSlots(): { label: string; iso: string }[] {
  const out: { label: string; iso: string }[] = [];
  const now = new Date();
  for (let d = 1; d <= 5; d++) {
    for (const hour of [10, 14]) {
      const dt = new Date(now);
      dt.setDate(now.getDate() + d);
      dt.setHours(hour, 0, 0, 0);
      out.push({
        label: dt.toLocaleDateString(undefined, { weekday: "short", month: "short", day: "numeric" }) + ` ${hour}:00`,
        iso: dt.toISOString(),
      });
    }
  }
  return out;
}

const SLOTS = nextSlots();

export default function BookScreen() {
  const { patient } = useSession();
  const [doctors, setDoctors] = useState<Doctor[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedDoctor, setSelectedDoctor] = useState<number | null>(null);
  const [slot, setSlot] = useState<string>(SLOTS[0].iso);
  const [reason, setReason] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    getDoctors()
      .then((list) => {
        setDoctors(list);
        if (list[0]) setSelectedDoctor(list[0].id);
      })
      .catch((e) => setError(e instanceof Error ? e.message : "Could not load doctors"))
      .finally(() => setLoading(false));
  }, []);

  async function submit() {
    if (!patient) {
      setError("Please sign in on the Appointments tab first.");
      return;
    }
    if (!selectedDoctor || !reason.trim()) {
      setError("Choose a doctor and enter a reason for your visit.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      await createAppointment({
        patient_id: patient.id,
        doctor_id: selectedDoctor,
        scheduled_at: slot,
        reason: reason.trim(),
      });
      setReason("");
      router.replace("/");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Booking failed");
    } finally {
      setBusy(false);
    }
  }

  if (loading) {
    return (
      <View style={s.center}>
        <ActivityIndicator color={colors.primary} />
      </View>
    );
  }

  return (
    <ScrollView style={s.container} contentContainerStyle={{ paddingBottom: 32 }}>
      <Text style={s.section}>1. Choose a doctor</Text>
      {doctors.map((d) => {
        const active = d.id === selectedDoctor;
        return (
          <Pressable key={d.id} onPress={() => setSelectedDoctor(d.id)} style={[s.card, active && s.cardActive]}>
            <Text style={s.cardTitle}>Dr. {d.full_name}</Text>
            <Text style={s.specialty}>{d.specialty}</Text>
            <Text style={s.muted}>{d.bio}</Text>
            <Text style={s.days}>Days: {d.available_days_json.join(", ")}</Text>
          </Pressable>
        );
      })}

      <Text style={s.section}>2. Pick a time</Text>
      <View style={s.chipWrap}>
        {SLOTS.map((item) => {
          const active = item.iso === slot;
          return (
            <Pressable key={item.iso} onPress={() => setSlot(item.iso)} style={[s.chip, active && s.chipActive]}>
              <Text style={[s.chipText, active && s.chipTextActive]}>{item.label}</Text>
            </Pressable>
          );
        })}
      </View>

      <Text style={s.section}>3. Reason for visit</Text>
      <TextInput
        style={[s.input, { minHeight: 80, textAlignVertical: "top" }]}
        placeholder="e.g. Annual check-up, skin rash, blood test review"
        placeholderTextColor={colors.subtle}
        multiline
        value={reason}
        onChangeText={setReason}
      />

      {error ? <Text style={s.error}>{error}</Text> : null}
      <Pressable style={s.primaryBtn} onPress={submit} disabled={busy}>
        <Text style={s.primaryBtnText}>{busy ? "Booking…" : "Request Appointment"}</Text>
      </Pressable>
    </ScrollView>
  );
}

const s = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.bg, padding: 16 },
  center: { flex: 1, backgroundColor: colors.bg, alignItems: "center", justifyContent: "center" },
  section: { fontSize: 15, fontWeight: "700", color: colors.text, marginTop: 12, marginBottom: 10 },
  card: { backgroundColor: colors.card, borderColor: colors.border, borderWidth: 1, borderRadius: 12, padding: 12, marginBottom: 10 },
  cardActive: { borderColor: colors.primary, borderWidth: 2 },
  cardTitle: { fontSize: 16, fontWeight: "700", color: colors.text },
  specialty: { fontSize: 13, color: colors.primary, marginTop: 2 },
  muted: { fontSize: 13, color: colors.muted, marginTop: 4 },
  days: { fontSize: 12, color: colors.subtle, marginTop: 4 },
  chipWrap: { flexDirection: "row", flexWrap: "wrap", gap: 8, marginBottom: 8 },
  chip: { backgroundColor: colors.card, borderColor: colors.border, borderWidth: 1, borderRadius: 8, paddingHorizontal: 10, paddingVertical: 8 },
  chipActive: { backgroundColor: colors.primary, borderColor: colors.primary },
  chipText: { color: colors.muted, fontSize: 12 },
  chipTextActive: { color: colors.text, fontWeight: "700" },
  input: {
    backgroundColor: colors.input,
    borderColor: colors.border,
    borderWidth: 1,
    borderRadius: 10,
    color: colors.text,
    padding: 12,
    marginBottom: 12,
    fontSize: 14,
  },
  primaryBtn: { backgroundColor: colors.primary, padding: 15, borderRadius: 10, alignItems: "center" },
  primaryBtnText: { color: colors.text, fontWeight: "700", fontSize: 15 },
  error: { color: colors.danger, marginBottom: 10, fontSize: 13 },
});
