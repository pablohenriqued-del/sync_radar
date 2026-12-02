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
import { Image } from "expo-image";
import { useState } from "react";
import { ChevronLeft, Shield, AlertTriangle, XCircle, Clock } from "lucide-react-native";

import { api, ClearanceConflict } from "@/src/api";
import { useTheme, spacing, radius } from "@/src/theme";
import { resolveMediaUrl } from "@/src/utils/media";

const FILTERS: {
  id: "all" | "blocked" | "pending" | "warning";
  label: string;
}[] = [
  { id: "all", label: "All" },
  { id: "blocked", label: "Blocked" },
  { id: "pending", label: "Pending" },
  { id: "warning", label: "Warnings" },
];

export default function ClearancePortal() {
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  const router = useRouter();
  const [filter, setFilter] = useState<(typeof FILTERS)[number]["id"]>("all");

  const q = useQuery({ queryKey: ["clearance"], queryFn: api.clearance });

  const rows = q.data?.flagged ?? [];
  const filtered =
    filter === "all"
      ? rows
      : rows.filter((r) =>
          r.enriched_status === filter ||
          r.conflicts.some((c) => c.severity === filter),
        );

  return (
    <View style={[styles.root, { backgroundColor: colors.surface }]} testID="clearance-portal">
      <ScrollView
        contentContainerStyle={{ paddingTop: insets.top, paddingBottom: 140 }}
        showsVerticalScrollIndicator={false}
      >
        <View style={styles.header}>
          <TouchableOpacity
            testID="clearance-back"
            onPress={() => (router.canGoBack() ? router.back() : router.replace("/(tabs)"))}
            activeOpacity={0.85}
            style={[styles.backBtn, { backgroundColor: colors.surfaceSecondary }]}
          >
            <ChevronLeft color={colors.onSurface} size={22} strokeWidth={2} />
          </TouchableOpacity>
        </View>

        <View style={{ paddingHorizontal: spacing.lg, marginTop: spacing.sm }}>
          <View style={styles.iconRow}>
            <View style={[styles.iconChip, { backgroundColor: colors.brandTertiary }]}>
              <Shield color={colors.brandPrimary} size={18} strokeWidth={2} />
            </View>
            <Text style={[styles.eyebrow, { color: colors.brandPrimary }]}>CLEARANCE PORTAL</Text>
          </View>
          <Text style={[styles.title, { color: colors.onSurface }]}>
            Direitos & conflitos
          </Text>
          <Text style={[styles.sub, { color: colors.muted }]}>
            Todas as faixas com sample, disputa territorial ou clearance pendente. Evite quotar
            antes de resolver.
          </Text>

          {/* KPI cards */}
          <View style={styles.kpiRow}>
            <KPI
              icon={<XCircle color={colors.error} size={16} strokeWidth={2} />}
              label="Blocked"
              value={q.data?.counts.blocked ?? 0}
              accent={colors.error}
            />
            <KPI
              icon={<Clock color={colors.warning} size={16} strokeWidth={2} />}
              label="Pending"
              value={q.data?.counts.pending ?? 0}
              accent={colors.warning}
            />
            <KPI
              icon={<AlertTriangle color={colors.info} size={16} strokeWidth={2} />}
              label="Warnings"
              value={q.data?.counts.warning ?? 0}
              accent={colors.info}
            />
          </View>
        </View>

        {/* Filters */}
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
                testID={`clr-filter-${f.id}`}
                onPress={() => setFilter(f.id)}
                activeOpacity={0.85}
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

        {q.isLoading && <ActivityIndicator color={colors.brandPrimary} style={{ marginTop: 40 }} />}
        {filtered.length === 0 && !q.isLoading && (
          <Text style={{ color: colors.muted, textAlign: "center", marginTop: 40 }}>
            No tracks for this filter.
          </Text>
        )}

        <View style={{ paddingHorizontal: spacing.lg, marginTop: spacing.md, gap: spacing.md }}>
          {filtered.map((row) => (
            <TouchableOpacity
              key={row.track.id}
              testID={`clr-track-${row.track.id}`}
              onPress={() => router.push(`/track/${row.track.id}`)}
              activeOpacity={0.88}
              style={[
                styles.card,
                { backgroundColor: colors.surfaceSecondary, borderColor: colors.border },
              ]}
            >
              <View style={styles.cardTop}>
                <Image source={{ uri: resolveMediaUrl(row.track.artwork_url) }} style={styles.art} contentFit="cover" />
                <View style={{ flex: 1 }}>
                  <View style={styles.rowTop}>
                    <Text style={[styles.trackTitle, { color: colors.onSurface }]} numberOfLines={1}>
                      {row.track.title}
                    </Text>
                    <StatusBadge status={row.enriched_status} />
                  </View>
                  <Text style={[styles.artist, { color: colors.muted }]} numberOfLines={1}>
                    {row.track.artist} · {row.track.year} · {row.track.genre}
                  </Text>
                </View>
              </View>

              {row.sample_info && (
                <View style={[styles.sampleBox, { backgroundColor: colors.surfaceTertiary }]}>
                  <Text style={[styles.sampleLbl, { color: colors.muted }]}>SAMPLE</Text>
                  <Text style={[styles.sampleTxt, { color: colors.onSurfaceTertiary }]}>
                    {row.sample_info}
                  </Text>
                </View>
              )}

              {row.conflicts.map((c, i) => (
                <ConflictRow key={i} conflict={c} />
              ))}
            </TouchableOpacity>
          ))}
        </View>
      </ScrollView>
    </View>
  );
}

function KPI({
  icon,
  label,
  value,
  accent,
}: {
  icon: React.ReactNode;
  label: string;
  value: number;
  accent: string;
}) {
  const { colors } = useTheme();
  return (
    <View
      style={[
        styles.kpi,
        { backgroundColor: colors.surfaceSecondary, borderColor: colors.border },
      ]}
    >
      {icon}
      <Text style={[styles.kpiValue, { color: accent }]}>{value}</Text>
      <Text style={[styles.kpiLabel, { color: colors.muted }]}>{label.toUpperCase()}</Text>
    </View>
  );
}

function StatusBadge({ status }: { status: "blocked" | "pending" | "clear" }) {
  const { colors } = useTheme();
  const map = {
    blocked: { bg: "rgba(255,69,58,0.18)", fg: "#FF6961", label: "BLOCKED" },
    pending: { bg: "rgba(255,214,10,0.16)", fg: "#FFD60A", label: "PENDING" },
    clear: { bg: "rgba(50,215,75,0.16)", fg: "#5EE07D", label: "CLEAR" },
  }[status];
  return (
    <View style={[styles.pill, { backgroundColor: map.bg }]}>
      <Text style={[styles.pillTxt, { color: map.fg }]}>{map.label}</Text>
    </View>
  );
}

function ConflictRow({ conflict }: { conflict: ClearanceConflict }) {
  const { colors } = useTheme();
  const sevMap = {
    blocked: { bg: "rgba(255,69,58,0.14)", fg: "#FF6961", icon: <XCircle color="#FF6961" size={14} strokeWidth={2} /> },
    pending: { bg: "rgba(255,214,10,0.12)", fg: "#FFD60A", icon: <Clock color="#FFD60A" size={14} strokeWidth={2} /> },
    warning: { bg: "rgba(10,132,255,0.14)", fg: "#4DA3FF", icon: <AlertTriangle color="#4DA3FF" size={14} strokeWidth={2} /> },
  }[conflict.severity];
  return (
    <View style={[styles.conflict, { backgroundColor: sevMap.bg }]}>
      <View style={styles.conflictHead}>
        {sevMap.icon}
        <Text style={[styles.conflictTerritory, { color: sevMap.fg }]}>
          {conflict.severity.toUpperCase()} · {conflict.territory}
        </Text>
      </View>
      <Text style={[styles.conflictTxt, { color: colors.onSurfaceTertiary }]}>{conflict.issue}</Text>
      {conflict.expires && (
        <Text style={[styles.conflictExpires, { color: colors.muted }]}>
          Expires: {conflict.expires}
        </Text>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1 },
  header: { paddingHorizontal: spacing.lg, paddingTop: 8 },
  backBtn: {
    width: 40,
    height: 40,
    borderRadius: 20,
    justifyContent: "center",
    alignItems: "center",
  },
  iconRow: { flexDirection: "row", alignItems: "center", gap: 8, marginBottom: spacing.md, marginTop: spacing.md },
  iconChip: { width: 32, height: 32, borderRadius: 8, justifyContent: "center", alignItems: "center" },
  eyebrow: { fontSize: 10, fontWeight: "800", letterSpacing: 2 },
  title: { fontSize: 32, fontWeight: "700", letterSpacing: -0.8 },
  sub: { fontSize: 13, marginTop: 6, lineHeight: 19 },

  kpiRow: { flexDirection: "row", gap: spacing.md, marginTop: spacing.xl },
  kpi: {
    flex: 1,
    borderWidth: StyleSheet.hairlineWidth,
    borderRadius: radius.md,
    padding: spacing.md,
  },
  kpiValue: { fontSize: 26, fontWeight: "700", letterSpacing: -0.6, marginTop: spacing.sm },
  kpiLabel: { fontSize: 10, fontWeight: "800", letterSpacing: 1.4, marginTop: 2 },

  chipsScroll: { marginTop: spacing.xl, height: 56, flexGrow: 0, flexShrink: 0 },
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
    gap: spacing.md,
  },
  cardTop: { flexDirection: "row", gap: spacing.md, alignItems: "center" },
  art: { width: 52, height: 52, borderRadius: 10 },
  rowTop: { flexDirection: "row", alignItems: "center", gap: 8 },
  trackTitle: { fontSize: 15, fontWeight: "700", letterSpacing: -0.3, flexShrink: 1 },
  artist: { fontSize: 12, marginTop: 2 },
  pill: { paddingHorizontal: 10, paddingVertical: 4, borderRadius: 999 },
  pillTxt: { fontSize: 10, fontWeight: "800", letterSpacing: 1.2 },

  sampleBox: { padding: spacing.md, borderRadius: radius.md },
  sampleLbl: { fontSize: 9, fontWeight: "800", letterSpacing: 1.2, marginBottom: 4 },
  sampleTxt: { fontSize: 12, lineHeight: 17 },

  conflict: { padding: spacing.md, borderRadius: radius.md },
  conflictHead: { flexDirection: "row", alignItems: "center", gap: 6, marginBottom: 6 },
  conflictTerritory: { fontSize: 10, fontWeight: "800", letterSpacing: 1.2 },
  conflictTxt: { fontSize: 12, lineHeight: 18 },
  conflictExpires: { fontSize: 10, fontWeight: "700", marginTop: 6, letterSpacing: 0.4 },
});
