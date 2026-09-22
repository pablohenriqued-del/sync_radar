import { View, Text, StyleSheet, ViewStyle } from "react-native";
import { useTheme } from "@/src/theme";

type Kind = "urgent" | "in-negotiation" | "shortlisted" | "closed-won" | "clear" | "pending" | "blocked";

const LABELS: Record<Kind, string> = {
  urgent: "URGENT",
  "in-negotiation": "IN NEGOTIATION",
  shortlisted: "SHORTLISTED",
  "closed-won": "CLOSED-WON",
  clear: "CLEAR",
  pending: "PENDING",
  blocked: "BLOCKED",
};

export function StatusPill({ kind, style }: { kind: Kind; style?: ViewStyle }) {
  const { colors } = useTheme();
  const map: Record<Kind, { bg: string; fg: string; dot: string }> = {
    urgent: { bg: "rgba(255,69,58,0.15)", fg: "#FF6961", dot: colors.error },
    "in-negotiation": { bg: "rgba(255,214,10,0.14)", fg: "#FFD60A", dot: colors.warning },
    shortlisted: { bg: "rgba(10,132,255,0.14)", fg: "#4DA3FF", dot: colors.info },
    "closed-won": { bg: "rgba(50,215,75,0.14)", fg: "#5EE07D", dot: colors.success },
    clear: { bg: "rgba(50,215,75,0.14)", fg: "#5EE07D", dot: colors.success },
    pending: { bg: "rgba(255,214,10,0.14)", fg: "#FFD60A", dot: colors.warning },
    blocked: { bg: "rgba(255,69,58,0.15)", fg: "#FF6961", dot: colors.error },
  };
  const c = map[kind];
  return (
    <View style={[styles.pill, { backgroundColor: c.bg }, style]}>
      <View style={[styles.dot, { backgroundColor: c.dot }]} />
      <Text style={[styles.label, { color: c.fg }]}>{LABELS[kind]}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  pill: {
    flexDirection: "row",
    alignItems: "center",
    paddingHorizontal: 10,
    paddingVertical: 5,
    borderRadius: 999,
    alignSelf: "flex-start",
    gap: 6,
  },
  dot: {
    width: 6,
    height: 6,
    borderRadius: 3,
  },
  label: {
    fontSize: 10,
    fontWeight: "700",
    letterSpacing: 0.8,
  },
});
