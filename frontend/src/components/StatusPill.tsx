import { View, Text, StyleSheet, ViewStyle } from "react-native";
import { useTheme } from "@/src/theme";

type Kind =
  | "urgente"
  | "em-negociação"
  | "shortlist"
  | "fechado"
  | "clear"
  | "pending"
  | "blocked"
  // legacy EN kinds (fallback, still used in clearance portal)
  | "urgent"
  | "in-negotiation"
  | "shortlisted"
  | "closed-won"
  | string;

const LABELS: Record<string, string> = {
  urgente: "URGENTE",
  "em-negociação": "EM NEGOCIAÇÃO",
  shortlist: "SHORTLIST",
  fechado: "FECHADO",
  clear: "LIBERADA",
  pending: "PENDENTE",
  blocked: "BLOQUEADA",
  urgent: "URGENTE",
  "in-negotiation": "EM NEGOCIAÇÃO",
  shortlisted: "SHORTLIST",
  "closed-won": "FECHADO",
};

export function StatusPill({ kind, style }: { kind: Kind; style?: ViewStyle }) {
  const { colors } = useTheme();

  type Palette = { bg: string; fg: string; dot: string };
  const paletteFor = (k: string): Palette => {
    switch (k) {
      case "urgente":
      case "urgent":
      case "blocked":
        return { bg: "rgba(255,69,58,0.15)", fg: "#FF6961", dot: colors.error };
      case "em-negociação":
      case "in-negotiation":
      case "pending":
        return { bg: "rgba(255,214,10,0.14)", fg: "#FFD60A", dot: colors.warning };
      case "shortlist":
      case "shortlisted":
        return { bg: "rgba(10,132,255,0.14)", fg: "#4DA3FF", dot: colors.info };
      case "fechado":
      case "closed-won":
      case "clear":
        return { bg: "rgba(50,215,75,0.14)", fg: "#5EE07D", dot: colors.success };
      default:
        return {
          bg: "rgba(255,255,255,0.08)",
          fg: "#CFCFD6",
          dot: colors.muted,
        };
    }
  };
  const c = paletteFor(kind);
  const label = LABELS[kind] ?? String(kind).toUpperCase();
  return (
    <View style={[styles.pill, { backgroundColor: c.bg }, style]}>
      <View style={[styles.dot, { backgroundColor: c.dot }]} />
      <Text style={[styles.label, { color: c.fg }]}>{label}</Text>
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
