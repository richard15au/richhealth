import { useRef, useState } from "react";
import {
  FlatList,
  KeyboardAvoidingView,
  Platform,
  Pressable,
  StyleSheet,
  Text,
  TextInput,
  View,
} from "react-native";

import { streamChat } from "@/lib/api";
import { useSession } from "@/lib/session";
import { colors } from "@/lib/theme";

const STARTERS = [
  "Find a dermatologist this week",
  "Do I need to fast for a blood test?",
  "Explain my lab report",
];

interface Msg {
  id: string;
  role: "user" | "assistant";
  text: string;
  sources?: string[];
  emergency?: boolean;
  tool?: string;
}

export default function AssistantScreen() {
  const { patient } = useSession();
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const sessionId = useRef<number | null>(null);
  const listRef = useRef<FlatList<Msg>>(null);

  const patchLast = (fn: (m: Msg) => Msg) =>
    setMsgs((all) => all.map((m, i) => (i === all.length - 1 ? fn(m) : m)));

  async function send(text: string) {
    const trimmed = text.trim();
    if (!trimmed || busy) return;
    setInput("");
    setBusy(true);
    const uid = String(Date.now());
    setMsgs((m) => [
      ...m,
      { id: `${uid}-u`, role: "user", text: trimmed },
      { id: `${uid}-a`, role: "assistant", text: "" },
    ]);

    try {
      await streamChat(
        { message: trimmed, session_id: sessionId.current, patient_id: patient?.id ?? null },
        (ev) => {
          if (ev.type === "text") patchLast((m) => ({ ...m, text: m.text + ev.text, tool: undefined }));
          else if (ev.type === "emergency") patchLast((m) => ({ ...m, emergency: true }));
          else if (ev.type === "tool") patchLast((m) => ({ ...m, tool: ev.name }));
          else if (ev.type === "sources") patchLast((m) => ({ ...m, sources: ev.sources }));
          else if (ev.type === "error") patchLast((m) => ({ ...m, text: ev.text }));
          else if (ev.type === "done") sessionId.current = ev.session_id;
          listRef.current?.scrollToEnd({ animated: true });
        }
      );
    } catch {
      patchLast((m) => ({ ...m, text: "Can't reach the RichHealth assistant right now." }));
    } finally {
      setBusy(false);
    }
  }

  return (
    <KeyboardAvoidingView
      style={s.container}
      behavior={Platform.OS === "ios" ? "padding" : undefined}
      keyboardVerticalOffset={90}
    >
      <Text style={s.disclaimer}>
        I can explain terms, share clinic prep info, and help book appointments—not diagnose or prescribe.
      </Text>

      <FlatList
        ref={listRef}
        data={msgs}
        keyExtractor={(m) => m.id}
        contentContainerStyle={{ padding: 14, gap: 10 }}
        ListEmptyComponent={
          <View style={s.starters}>
            <Text style={s.starterLabel}>Try asking:</Text>
            {STARTERS.map((q) => (
              <Pressable key={q} onPress={() => send(q)} style={s.starterBtn}>
                <Text style={s.starterText}>{q}</Text>
              </Pressable>
            ))}
          </View>
        }
        renderItem={({ item, index }) => {
          const isUser = item.role === "user";
          const isLast = index === msgs.length - 1;
          return (
            <View style={{ alignItems: isUser ? "flex-end" : "flex-start" }}>
              <View
                style={[
                  s.bubble,
                  isUser ? s.userBubble : s.aiBubble,
                  item.emergency && s.emergencyBubble,
                ]}
              >
                <Text style={s.bubbleText}>
                  {item.text || (busy && isLast ? (item.tool ? `Running ${item.tool}…` : "…") : "")}
                </Text>
              </View>
              {item.sources?.length ? (
                <Text style={s.sources}>Sources: {item.sources.join(", ")}</Text>
              ) : null}
            </View>
          );
        }}
      />

      <View style={s.bar}>
        <TextInput
          style={s.input}
          value={input}
          onChangeText={setInput}
          placeholder="Ask RichHealth Assistant…"
          placeholderTextColor={colors.subtle}
          onSubmitEditing={() => send(input)}
          returnKeyType="send"
        />
        <Pressable style={[s.sendBtn, busy && { opacity: 0.5 }]} onPress={() => send(input)} disabled={busy}>
          <Text style={s.sendText}>Send</Text>
        </Pressable>
      </View>
    </KeyboardAvoidingView>
  );
}

const s = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.bg },
  disclaimer: {
    backgroundColor: colors.card,
    color: colors.muted,
    fontSize: 12,
    paddingHorizontal: 14,
    paddingVertical: 8,
    borderBottomWidth: 1,
    borderBottomColor: colors.border,
  },
  starters: { gap: 8, marginTop: 12 },
  starterLabel: { color: colors.muted, fontSize: 13, marginBottom: 4 },
  starterBtn: { backgroundColor: colors.card, borderColor: colors.border, borderWidth: 1, borderRadius: 10, padding: 12 },
  starterText: { color: colors.text, fontSize: 14 },
  bubble: { maxWidth: "88%", borderRadius: 14, paddingHorizontal: 13, paddingVertical: 10 },
  userBubble: { backgroundColor: colors.primary },
  aiBubble: { backgroundColor: colors.card, borderColor: colors.border, borderWidth: 1 },
  emergencyBubble: { backgroundColor: colors.dangerBg, borderColor: colors.danger, borderWidth: 1 },
  bubbleText: { color: colors.text, fontSize: 14, lineHeight: 20 },
  sources: { color: colors.subtle, fontSize: 11, marginTop: 4 },
  bar: {
    flexDirection: "row",
    gap: 8,
    padding: 10,
    borderTopWidth: 1,
    borderTopColor: colors.border,
    backgroundColor: colors.card,
  },
  input: {
    flex: 1,
    backgroundColor: colors.input,
    borderColor: colors.border,
    borderWidth: 1,
    borderRadius: 10,
    color: colors.text,
    paddingHorizontal: 12,
    paddingVertical: 10,
    fontSize: 14,
  },
  sendBtn: { backgroundColor: colors.primary, borderRadius: 10, paddingHorizontal: 16, justifyContent: "center" },
  sendText: { color: colors.text, fontWeight: "700", fontSize: 14 },
});
