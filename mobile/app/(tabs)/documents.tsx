import * as DocumentPicker from "expo-document-picker";
import * as ImagePicker from "expo-image-picker";
import { useState } from "react";
import { ActivityIndicator, Pressable, ScrollView, StyleSheet, Text, View } from "react-native";

import { analyzeDocument, DocumentAnalysis } from "@/lib/api";
import { useSession } from "@/lib/session";
import { colors } from "@/lib/theme";

const FLAG_COLOR: Record<string, string> = {
  high: colors.danger,
  low: colors.warning,
  normal: colors.primary,
};

export default function DocumentsScreen() {
  const { patient } = useSession();
  const [result, setResult] = useState<DocumentAnalysis | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function runAnalysis(file: { uri: string; name: string; mimeType: string }) {
    setBusy(true);
    setError("");
    setResult(null);
    try {
      setResult(await analyzeDocument(file, patient?.id));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Analysis failed");
    } finally {
      setBusy(false);
    }
  }

  async function pickPdfOrImage() {
    const res = await DocumentPicker.getDocumentAsync({
      type: ["application/pdf", "image/png", "image/jpeg"],
      copyToCacheDirectory: true,
    });
    if (res.canceled || !res.assets[0]) return;
    const asset = res.assets[0];
    await runAnalysis({
      uri: asset.uri,
      name: asset.name || "sample.pdf",
      mimeType: asset.mimeType || "application/pdf",
    });
  }

  async function pickPhoto() {
    const res = await ImagePicker.launchImageLibraryAsync({
      mediaTypes: ["images"],
      quality: 0.85,
    });
    if (res.canceled || !res.assets[0]) return;
    const asset = res.assets[0];
    await runAnalysis({
      uri: asset.uri,
      name: asset.fileName || "prescription.jpg",
      mimeType: asset.mimeType || "image/jpeg",
    });
  }

  return (
    <ScrollView style={s.container} contentContainerStyle={{ paddingBottom: 32 }}>
      <Text style={s.title}>Lab Report &amp; Prescription Explainer</Text>
      <Text style={s.notice}>
        Use synthetic sample documents only. Summaries are educational and not a medical diagnosis.
      </Text>

      <View style={s.btnRow}>
        <Pressable style={s.primaryBtn} onPress={pickPdfOrImage} disabled={busy}>
          <Text style={s.primaryBtnText}>Pick PDF / File</Text>
        </Pressable>
        <Pressable style={s.secondaryBtn} onPress={pickPhoto} disabled={busy}>
          <Text style={s.secondaryBtnText}>Choose Photo</Text>
        </Pressable>
      </View>

      {busy ? <ActivityIndicator color={colors.primary} style={{ marginVertical: 20 }} /> : null}
      {error ? <Text style={s.error}>{error}</Text> : null}

      {result && (
        <View style={{ gap: 12, marginTop: 12 }}>
          <View style={s.card}>
            <Text style={s.cardHeading}>Plain-English Summary</Text>
            <Text style={s.body}>{result.plain_summary}</Text>
          </View>

          {result.metrics.map((m) => (
            <View key={m.name} style={s.card}>
              <Text style={s.muted}>{m.name}</Text>
              <Text style={[s.metricValue, { color: FLAG_COLOR[m.flag] || colors.text }]}>
                {m.value} {m.unit}
              </Text>
              <Text style={s.subtle}>
                Reference: {m.reference_range || "n/a"} · {m.flag}
              </Text>
            </View>
          ))}

          {result.medications.map((m) => (
            <View key={m.name} style={s.card}>
              <Text style={s.cardHeading}>
                {m.name} {m.strength}
              </Text>
              <Text style={s.body}>{m.dosage_schedule}</Text>
              {m.duration ? <Text style={s.subtle}>{m.duration}</Text> : null}
            </View>
          ))}

          {result.questions_for_doctor.length > 0 && (
            <View style={s.card}>
              <Text style={s.cardHeading}>Questions to ask your doctor</Text>
              {result.questions_for_doctor.map((q) => (
                <Text key={q} style={s.bullet}>
                  • {q}
                </Text>
              ))}
            </View>
          )}
        </View>
      )}
    </ScrollView>
  );
}

const s = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.bg, padding: 16 },
  title: { fontSize: 20, fontWeight: "700", color: colors.text, marginBottom: 6 },
  notice: { fontSize: 12, color: colors.muted, marginBottom: 16 },
  btnRow: { flexDirection: "row", gap: 10 },
  primaryBtn: { flex: 1, backgroundColor: colors.primary, padding: 14, borderRadius: 10, alignItems: "center" },
  primaryBtnText: { color: colors.text, fontWeight: "700", fontSize: 14 },
  secondaryBtn: {
    flex: 1,
    backgroundColor: colors.card,
    borderColor: colors.border,
    borderWidth: 1,
    padding: 14,
    borderRadius: 10,
    alignItems: "center",
  },
  secondaryBtnText: { color: colors.text, fontWeight: "600", fontSize: 14 },
  card: { backgroundColor: colors.card, borderColor: colors.border, borderWidth: 1, borderRadius: 12, padding: 14 },
  cardHeading: { fontSize: 16, fontWeight: "700", color: colors.text, marginBottom: 6 },
  metricValue: { fontSize: 22, fontWeight: "700", marginVertical: 4 },
  body: { fontSize: 14, color: colors.text, lineHeight: 20 },
  muted: { fontSize: 13, color: colors.muted },
  subtle: { fontSize: 12, color: colors.subtle },
  bullet: { fontSize: 14, color: colors.text, marginTop: 4, lineHeight: 20 },
  error: { color: colors.danger, marginTop: 12, fontSize: 13 },
});
