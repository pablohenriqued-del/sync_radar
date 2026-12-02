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

import { api, Briefing } from "@/src/api";
import { useTheme, spacing, radius } from "@/src/theme";
import { StatusPill } from "@/src/components/StatusPill";

const FILTERS: { id: string; label: string; status?: Briefing["status"] }[] = [
  { id: "all", label: "All" },
  { id: "urgent", label: "Urgent", status: "urgent" },
  { id: "in-negotiation", label: "In Negotiation", status: "in-negotiation" },
  { id: "shortlisted", label: "Shortlisted", status: "shortlisted" },
  { id: "closed-won", label: "Closed-Won", status: "closed-won" },
];

function formatBRL(n: number) {
  if (n >= 1_000_000) return `R$ ${(n / 1_000_000).toFixed(1)}M`.replace(".", ",");
  if (n >= 1_000) return `R$ ${(n / 1_000).toFixed(0)}k`;
  return `R$ ${n}`;
}

function daysAgo(iso: string) {
  const then = new Date(iso).getTime();
  const now = Date.now();
  const days = Math.floor((now - then) / 86_400_000);
  if (days <= 0) return "today";
  if (days === 1) return "1d ago";
  return `${days}d ago`;
}

export default function BriefingsScreen() {
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  const router = useRouter();
  const [filter, setFilter] = useState("all");

  const briefings = useQuery({ queryKey: ["briefings"], queryFn: api.briefings });

  const filtered =
    filter === "all"
      ? briefings.data
      : briefings.data?.filter((b) => b.status === (filter as Briefing["status"]));

  return (
    <View style={[styles.root, { backgroundColor: colors.surface }]} testID="briefings-screen">
      <View style={{ paddingTop: insets.top, paddingHorizontal: spacing.lg }}>
        <Text style={[styles.eyebrow, { color: colors.brandPrimary }]}>BRIEFINGS</Text>
        <Text style={[styles.title, { color: colors.onSurface }]}>Deal pipeline</Text>
        <Text style={[styles.sub, { color: colors.muted }]}>
          Active sync licensing requests across the roster
        </Text>
      </View>

      {/* Filter chips */}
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
        {briefings.isLoading && <ActivityIndicator color={colors.brandPrimary} />}
        {filtered?.length === 0 && (
          <Text style={{ color: colors.muted, textAlign: "center", marginTop: 40 }}>
            No briefings for this filter.
          </Text>
        )}
        {filtered?.map((b) => (
          <TouchableOpacity
            key={b.id}
            testID={`briefing-${b.id}`}
            onPress={() => router.push(`/briefing/${b.id}`)}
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
              {b.brief}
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
                <Text style={[styles.metaLabel, { color: colors.muted }]}>MEDIA</Text>
                <Text style={[styles.metaVal, { color: colors.onSurface }]} numberOfLines={1}>
                  {b.media}
                </Text>
              </View>
              <View style={[styles.metaDivider, { backgroundColor: colors.border }]} />
              <View style={styles.metaCell}>
                <Text style={[styles.metaLabel, { color: colors.muted }]}>WHEN</Text>
                <Text style={[styles.metaVal, { color: colors.onSurface }]}>
                  {daysAgo(b.created_at)}
                </Text>
              </View>
            </View>

            <View style={styles.footer}>
              <Text style={[styles.footTxt, { color: colors.muted }]}>
                {b.matched_tracks.length} tracks curated · {b.territory} · {b.exclusivity}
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
  eyebrow: {
    fontSize: 10,
    fontWeight: "800",
    letterSpacing: 2,
    marginTop: spacing.md,
    marginBottom: 6,
  },
  title: { fontSize: 32, fontWeight: "700", letterSpacing: -0.8 },
  sub: { fontSize: 13, marginTop: 4, lineHeight: 18 },

  chipsScroll: { marginTop: spacing.lg, height: 56, flexGrow: 0, flexShrink: 0 },
  chipsRow: {
    paddingHorizontal: spacing.lg,
    gap: 8,
    alignItems: "center",
  },
  chip: {
    flexShrink: 0,
    height: 36,
    paddingHorizontal: 14,
    borderRadius: 999,
    borderWidth: StyleSheet.hairlineWidth,
    justifyContent: "center",
  },
  chipTxt: { fontSize: 12, fontWeight: "700", letterSpacing: 0.3 },

  card: {
    borderRadius: radius.lg,
    borderWidth: StyleSheet.hairlineWidth,
    padding: spacing.lg,
  },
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
