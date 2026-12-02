import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  ActivityIndicator,
} from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { useQuery } from "@tanstack/react-query";
import { useRouter } from "expo-router";
import { useState } from "react";
import { Plus } from "lucide-react-native";

import { api, Deal } from "@/src/api";
import { useTheme, spacing, radius } from "@/src/theme";
import { StatusPill } from "@/src/components/StatusPill";

const FILTERS: { id: string; label: string; status?: string }[] = [
  { id: "all", label: "Todos" },
  { id: "urgente", label: "Urgentes", status: "urgente" },
  { id: "em-negociação", label: "Em negociação", status: "em-negociação" },
  { id: "shortlist", label: "Shortlist", status: "shortlist" },
  { id: "fechado", label: "Fechados", status: "fechado" },
];

function formatBRL(n: number) {
  if (n >= 1_000_000) return `R$ ${(n / 1_000_000).toFixed(1).replace(".", ",")}M`;
  if (n >= 1_000) return `R$ ${(n / 1_000).toFixed(0)}k`;
  return `R$ ${n}`;
}

function daysAgo(iso: string) {
  if (!iso) return "—";
  const then = new Date(iso).getTime();
  const now = Date.now();
  const days = Math.floor((now - then) / 86_400_000);
  if (days <= 0) return "hoje";
  if (days === 1) return "1d atrás";
  return `${days}d atrás`;
}

export default function DealsScreen() {
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  const router = useRouter();
  const [filter, setFilter] = useState("all");

  const deals = useQuery({ queryKey: ["deals"], queryFn: api.deals });

  const filtered =
    filter === "all"
      ? deals.data
      : deals.data?.filter((b: Deal) => b.status === (filter as Deal["status"]));

  return (
    <View style={[styles.root, { backgroundColor: colors.surface }]} testID="deals-screen">
      <View style={{ paddingTop: insets.top, paddingHorizontal: spacing.lg }}>
        <View style={styles.headerRow}>
          <View style={{ flex: 1 }}>
            <Text style={[styles.eyebrow, { color: colors.brandPrimary }]}>DEAL PIPELINE</Text>
            <Text style={[styles.title, { color: colors.onSurface }]}>Deals ativos</Text>
            <Text style={[styles.sub, { color: colors.muted }]}>
              Briefings e negociações de sync licensing do time Sony Music
            </Text>
          </View>
          <TouchableOpacity
            testID="new-deal-fab"
            onPress={() => router.push("/new-deal")}
            activeOpacity={0.88}
            style={[styles.newBtn, { backgroundColor: colors.brandPrimary }]}
          >
            <Plus color={colors.onBrandPrimary} size={18} strokeWidth={2.4} />
            <Text style={[styles.newTxt, { color: colors.onBrandPrimary }]}>Novo Deal</Text>
          </TouchableOpacity>
        </View>
      </View>

      <ScrollView
        horizontal
        showsHorizontalScrollIndicator={false}
        contentContainerStyle={styles.chipsRow}
        style={styles.chipsScroll}
      >
        {FILTERS.map((f) => {
          const active = filter === f.id;
          return (
            <TouchableOpacity
              key={f.id}
              testID={`filter-${f.id}`}
              onPress={() => setFilter(f.id)}
              activeOpacity={0.8}
              style={[
                styles.chip,
                {
                  backgroundColor: active ? colors.brandPrimary : colors.surfaceSecondary,
                  borderColor: active ? colors.brandPrimary : colors.border,
                },
              ]}
            >
              <Text
                style={[
                  styles.chipTxt,
                  { color: active ? colors.onBrandPrimary : colors.onSurfaceTertiary },
                ]}
              >
                {f.label}
              </Text>
            </TouchableOpacity>
          );
        })}
      </ScrollView>

      <ScrollView
        contentContainerStyle={{
          padding: spacing.lg,
          paddingBottom: 140,
          gap: spacing.md,
        }}
        showsVerticalScrollIndicator={false}
      >
        {deals.isLoading && <ActivityIndicator color={colors.brandPrimary} />}
        {filtered?.length === 0 && (
          <Text style={{ color: colors.muted, textAlign: "center", marginTop: 40 }}>
            Nenhum deal neste filtro.
          </Text>
        )}
        {filtered?.map((b) => (
          <TouchableOpacity
            key={b.id}
            testID={`deal-${b.id}`}
            onPress={() => router.push(`/deal/${b.id}`)}
            activeOpacity={0.85}
            style={[
              styles.card,
              { backgroundColor: colors.surfaceSecondary, borderColor: colors.border },
            ]}
          >
            <View style={styles.cardTop}>
              <View style={{ flex: 1 }}>
                <Text style={[styles.client, { color: colors.muted }]}>{b.client}</Text>
                <Text style={[styles.project, { color: colors.onSurface }]} numberOfLines={1}>
                  {b.project}
                </Text>
              </View>
              <StatusPill kind={b.status} />
            </View>

            <Text style={[styles.brief, { color: colors.onSurfaceTertiary }]} numberOfLines={2}>
              {b.brief || "Sem briefing descrito."}
            </Text>

            <View style={styles.meta}>
              <View style={styles.metaCell}>
                <Text style={[styles.metaLabel, { color: colors.muted }]}>BUDGET</Text>
                <Text style={[styles.metaVal, { color: colors.brandPrimary }]}>
                  {formatBRL(b.budget_brl)}
                </Text>
              </View>
              <View style={[styles.metaDivider, { backgroundColor: colors.border }]} />
              <View style={styles.metaCell}>
                <Text style={[styles.metaLabel, { color: colors.muted }]}>MÍDIA</Text>
                <Text style={[styles.metaVal, { color: colors.onSurface }]} numberOfLines={1}>
                  {b.media}
                </Text>
              </View>
              <View style={[styles.metaDivider, { backgroundColor: colors.border }]} />
              <View style={styles.metaCell}>
                <Text style={[styles.metaLabel, { color: colors.muted }]}>QUANDO</Text>
                <Text style={[styles.metaVal, { color: colors.onSurface }]}>
                  {daysAgo(b.created_at)}
                </Text>
              </View>
            </View>

            <View style={styles.footer}>
              <Text style={[styles.footTxt, { color: colors.muted }]}>
                {b.matched_tracks.length} faixa(s) · {b.territory} · {b.exclusivity}
                {b.custom ? " · criado no app" : ""}
              </Text>
            </View>
          </TouchableOpacity>
        ))}
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1 },
  headerRow: { flexDirection: "row", alignItems: "flex-start", gap: 10 },
  eyebrow: {
    fontSize: 10,
    fontWeight: "800",
    letterSpacing: 2,
    marginTop: spacing.md,
    marginBottom: 6,
  },
  title: { fontSize: 30, fontWeight: "700", letterSpacing: -0.8 },
  sub: { fontSize: 12, marginTop: 4, lineHeight: 18 },

  newBtn: {
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    paddingHorizontal: 14,
    paddingVertical: 10,
    borderRadius: 999,
    marginTop: spacing.lg,
  },
  newTxt: { fontSize: 12, fontWeight: "800", letterSpacing: 0.3 },

  chipsScroll: { marginTop: spacing.lg, height: 56, flexGrow: 0, flexShrink: 0 },
  chipsRow: { paddingHorizontal: spacing.lg, gap: 8, alignItems: "center" },
  chip: {
    flexShrink: 0,
    height: 36,
    paddingHorizontal: 14,
    borderRadius: 999,
    borderWidth: StyleSheet.hairlineWidth,
    justifyContent: "center",
  },
  chipTxt: { fontSize: 12, fontWeight: "700", letterSpacing: 0.3 },

  card: { borderRadius: radius.lg, borderWidth: StyleSheet.hairlineWidth, padding: spacing.lg },
  cardTop: {
    flexDirection: "row",
    alignItems: "flex-start",
    gap: 12,
    marginBottom: spacing.md,
  },
  client: {
    fontSize: 11,
    fontWeight: "700",
    letterSpacing: 1.2,
    marginBottom: 4,
    textTransform: "uppercase",
  },
  project: { fontSize: 18, fontWeight: "700", letterSpacing: -0.3 },
  brief: { fontSize: 13, lineHeight: 19 },
  meta: {
    flexDirection: "row",
    alignItems: "stretch",
    marginTop: spacing.lg,
    paddingTop: spacing.md,
    borderTopWidth: StyleSheet.hairlineWidth,
    borderTopColor: "rgba(255,255,255,0.08)",
  },
  metaCell: { flex: 1 },
  metaDivider: { width: StyleSheet.hairlineWidth, marginHorizontal: 10 },
  metaLabel: { fontSize: 9, fontWeight: "800", letterSpacing: 1.2, marginBottom: 4 },
  metaVal: { fontSize: 14, fontWeight: "700" },
  footer: {
    marginTop: spacing.md,
    paddingTop: spacing.md,
    borderTopWidth: StyleSheet.hairlineWidth,
    borderTopColor: "rgba(255,255,255,0.05)",
  },
  footTxt: { fontSize: 11, letterSpacing: 0.3 },
});
