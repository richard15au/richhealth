import { Link, Stack } from "expo-router";
import { StyleSheet, Text, View } from "react-native";

import { colors } from "@/lib/theme";

export default function NotFoundScreen() {
  return (
    <>
      <Stack.Screen options={{ title: "Not found" }} />
      <View style={s.container}>
        <Text style={s.title}>This screen doesn&apos;t exist.</Text>
        <Link href="/" style={s.link}>
          <Text style={s.linkText}>Go to home screen</Text>
        </Link>
      </View>
    </>
  );
}

const s = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.bg, alignItems: "center", justifyContent: "center", padding: 20 },
  title: { fontSize: 18, fontWeight: "700", color: colors.text },
  link: { marginTop: 15, paddingVertical: 12 },
  linkText: { fontSize: 14, color: colors.primary },
});
