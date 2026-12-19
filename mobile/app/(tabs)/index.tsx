import { useFocusEffect } from "expo-router";
import { useCallback, useState } from "react";
import {
  ActivityIndicator,
  Alert,
  FlatList,
  Pressable,
  RefreshControl,
  StyleSheet,
  Text,
  TextInput,
  View,
} from "react-native";

import { Appointment, cancelAppointment, getAppointments } from "@/lib/api";
import { useSession } from "@/lib/session";
import { colors } from "@/lib/theme";

const STATUS_COLOR: Record<Appointment["status"], string> = {
  confirmed: colors.primary,
  completed: colors.info,
  pending: colors.warning,
  cancelled: colors.danger,
};

export default function AppointmentsScreen() {
  const { patient, loading, signIn, signOut } = useSession();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [appointments, setAppointments] = useState<Appointment[]>([]);
  const [refreshing, setRefreshing] = useState(false);

  const load = useCallback(async () => {
    if (!patient) return;
    setRefreshing(true);
    setError("");
    try {
      setAppointments(await getAppointments(patient.id));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not load appointments");
    } finally {
      setRefreshing(false);
    }
  }, [patient]);

  useFocusEffect(
    useCallback(() => {
      load();
    }, [load])
  );

  async function handleSignIn() {
    if (!name.trim() || !email.trim()) {
      setError("Please enter your full name and email.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      await signIn({ full_name: name.trim(), email: email.trim(), phone: phone.trim() });
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not reach RichHealth API");
    } finally {
      setBusy(false);
    }
  }

  function confirmCancel(appt: Appointment) {
    Alert.alert("Cancel appointment?", `Dr. ${appt.doctor.full_name} on ${new Date(appt.scheduled_at).toLocaleString()}`, [
      { text: "Keep", style: "cancel" },
      {
        text: "Cancel",
        style: "destructive",
        onPress: async () => {
          try {
            await cancelAppointment(appt.id);
            load();
          } catch (e) {
            setError(e instanceof Error ? e.message : "Cancel failed");
          }
        },
      },
    ]);
  }

  if (loading) {
    return (
      <View style={s.center}>
        <ActivityIndicator color={colors.primary} />
      </View>
    );
  }

  if (!patient) {
    return (
      <View style={s.container}>
        <Text style={s.brand}>RichHealth</Text>
        <Text style={s.subtitle}>Sign in with your synthetic demo profile to book and manage appointments.</Text>
        <TextInput
          style={s.input}
          placeholder="Full name (e.g. Sam Example)"
          placeholderTextColor={colors.subtle}
          value={name}
          onChangeText={setName}
        />
        <TextInput
          style={s.input}
          placeholder="Email (e.g. sam@example.test)"
          placeholderTextColor={colors.subtle}
          autoCapitalize="none"
          keyboardType="email-address"
          value={email}
          onChangeText={setEmail}
        />
        <TextInput
          style={s.input}
          placeholder="Phone (optional)"
          placeholderTextColor={colors.subtle}
          keyboardType="phone-pad"
          value={phone}
          onChangeText={setPhone}
        />
        {error ? <Text style={s.error}>{error}</Text> : null}
        <Pressable style={s.primaryBtn} onPress={handleSignIn} disabled={busy}>
          <Text style={s.primaryBtnText}>{busy ? "Signing in…" : "Get Started"}</Text>
        </Pressable>
      </View>
    );
  }

  return (
    <View style={s.container}>
      <View style={s.headerRow}>
        <View>
          <Text style={s.title}>Hi, {patient.full_name}</Text>
          <Text style={s.muted}>{patient.email}</Text>
        </View>
        <Pressable onPress={signOut} style={s.ghostBtn}>
          <Text style={s.ghostBtnText}>Sign out</Text>
        </Pressable>
      </View>
      {error ? <Text style={s.error}>{error}</Text> : null}
      <FlatList
        data={appointments}
        keyExtractor={(item) => String(item.id)}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={load} tintColor={colors.primary} />}
        ListEmptyComponent={<Text style={s.empty}>No appointments yet. Open the Book tab to schedule one.</Text>}
        renderItem={({ item }) => (
          <View style={s.card}>
            <View style={s.rowBetween}>
              <Text style={s.cardTitle}>Dr. {item.doctor.full_name}</Text>
              <Text style={[s.badge, { color: STATUS_COLOR[item.status] }]}>{item.status}</Text>
            </View>
            <Text style={s.muted}>{item.doctor.specialty}</Text>
            <Text style={s.date}>{new Date(item.scheduled_at).toLocaleString()}</Text>
            {item.reason ? <Text style={s.body}>{item.reason}</Text> : null}
            {(item.status === "pending" || item.status === "confirmed") && (
              <Pressable onPress={() => confirmCancel(item)} style={s.cancelBtn}>
                <Text style={s.cancelBtnText}>Cancel appointment</Text>
              </Pressable>
            )}
          </View>
        )}
      />
    </View>
  );
}

const s = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.bg, padding: 16 },
  center: { flex: 1, backgroundColor: colors.bg, alignItems: "center", justifyContent: "center" },
  brand: { fontSize: 28, fontWeight: "700", color: colors.primary, marginTop: 24, marginBottom: 8 },
  title: { fontSize: 20, fontWeight: "700", color: colors.text },
  subtitle: { fontSize: 14, color: colors.muted, marginBottom: 20 },
  muted: { fontSize: 13, color: colors.muted },
  body: { fontSize: 14, color: colors.text, marginTop: 6 },
  date: { fontSize: 13, color: colors.info, marginTop: 4 },
  input: {
    backgroundColor: colors.input,
    borderColor: colors.border,
    borderWidth: 1,
    borderRadius: 10,
    color: colors.text,
    padding: 14,
    marginBottom: 12,
    fontSize: 15,
  },
  primaryBtn: { backgroundColor: colors.primary, padding: 15, borderRadius: 10, alignItems: "center", marginTop: 4 },
  primaryBtnText: { color: colors.text, fontWeight: "700", fontSize: 15 },
  headerRow: { flexDirection: "row", justifyContent: "space-between", alignItems: "center", marginBottom: 16 },
  ghostBtn: { borderColor: colors.border, borderWidth: 1, paddingHorizontal: 12, paddingVertical: 6, borderRadius: 8 },
  ghostBtnText: { color: colors.muted, fontSize: 13 },
  card: { backgroundColor: colors.card, borderColor: colors.border, borderWidth: 1, borderRadius: 12, padding: 14, marginBottom: 12 },
  rowBetween: { flexDirection: "row", justifyContent: "space-between", alignItems: "center" },
  cardTitle: { fontSize: 16, fontWeight: "700", color: colors.text },
  badge: { fontSize: 12, fontWeight: "700", textTransform: "uppercase" },
  cancelBtn: { marginTop: 10, alignSelf: "flex-start" },
  cancelBtnText: { color: colors.danger, fontSize: 13, fontWeight: "600" },
  error: { color: colors.danger, marginBottom: 10, fontSize: 13 },
  empty: { color: colors.subtle, textAlign: "center", marginTop: 40, fontSize: 14 },
});
