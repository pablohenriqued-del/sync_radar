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
import { useLocalSearchParams, useRouter } from "expo-router";
import { Image } from "expo-image";
import { ChevronLeft, ArrowRight, MapPin, Tv, Clock, Lock, Users2 } from "lucide-react-native";
import { useState } from "react";
import * as Haptics from "expo-haptics";
import { Platform } from "react-native";

import { api } from "@/src/api";
import { useTheme, spacing, radius } from "@/src/theme";
import { StatusPill } from "@/src/components/StatusPill";

function formatBRL(n: number) {
  if (n >= 1_000_000) return `R$ ${(n / 1_000_000).toFixed(2).replace(".", ",")}M`;
  if (n >= 1_000) return `R$ ${(n / 1_000).toFixed(0)}k`;
  return `R$ ${n.toLocaleString("pt-BR")}`;
}

export default function BriefingDetail() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  const router = useRouter();

  const brief = useQuery({ queryKey: ["briefing", id], queryFn: () => api.briefing(id!) });
  const [creating, setCreating] = useState(false);

  async function createRoom() {
    if (!brief.data) return;
    if (Platform.OS !== "web") Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Medium);
    setCreating(true);
    try {
      const room = await api.createDealRoom({
        briefing_id: brief.data.id,
        track_ids: brief.data.matched_tracks,
      });
      router.push(`/room/${room.code}`);
    } catch {
      // noop
    } finally {
      setCreating(false);
    }
  }

  if (brief.isLoading || !brief.data) {
    return (
      <View style={[styles.center, { backgroundColor: colors.surface }]}>
        <ActivityIndicator color={colors.brandPrimary} />
      </View>
    );
  }
  const b = brief.data;

  return (
    <View style={[styles.root, { backgroundColor: colors.surface }]} testID={`briefing-${b.id}`}>
      <ScrollView
        contentContainerStyle={{
          paddingTop: insets.top,
          paddingBottom: 140,
        }}
        showsVerticalScrollIndicator={false}
      >
        <View style={styles.header}>
          <TouchableOpacity
            testID="brief-back"
            onPress={() => router.back()}
            activeOpacity={0.85}
            style={[styles.backBtn, { backgroundColor: colors.surfaceSecondary }]}
          >
            <ChevronLeft color={colors.onSurface} size={22} strokeWidth={2} />
          </TouchableOpacity>
          <StatusPill kind={b.status} />
        </View>

        <View style={{ paddingHorizontal: spacing.lg, marginTop: spacing.md }}>
          <Text style={[styles.eyebrow, { color: colors.brandPrimary }]}>
            {b.client.toUpperCase()}
          </Text>
          <Text style={[styles.title, { color: colors.onSurface }]}>{b.project}</Text>
          <Text style={[styles.brief, { color: colors.onSurfaceTertiary }]}>{b.brief}</Text>
        </View>

        {/* Meta grid */}
        <View style={styles.metaWrap}>
          <MetaCard
            icon={<Tv color={colors.muted} size={16} strokeWidth={2} />}
            label="Budget"
            value={formatBRL(b.budget_brl)}
            accent={colors.brandPrimary}
          />
          <MetaCard
            icon={<MapPin color={colors.muted} size={16} strokeWidth={2} />}
            label="Território"
            value={b.territory}
          />
          <MetaCard
            icon={<Clock color={colors.muted} size={16} strokeWidth={2} />}
            label="Prazo"
            value={`${b.duration_months} meses`}
          />
          <MetaCard
            icon={<Lock color={colors.muted} size={16} strokeWidth={2} />}
            label="Exclusividade"
            value={b.exclusivity}
          />
        </View>

        <View style={{ paddingHorizontal: spacing.lg, marginTop: spacing.xxl }}>
          <TouchableOpacity
            testID="create-deal-room"
            onPress={createRoom}
            disabled={creating}
            activeOpacity={0.88}
            style={[styles.dealBtn, { backgroundColor: colors.brandPrimary }]}
          >
            {creating ? (
              <ActivityIndicator color={colors.onBrandPrimary} />
            ) : (
              <>
                <Users2 color={colors.onBrandPrimary} size={18} strokeWidth={2.2} />
                <Text style={[styles.dealTxt, { color: colors.onBrandPrimary }]}>
                  Criar Deal Room compartilhável
                </Text>
              </>
            )}
          </TouchableOpacity>
        </View>

        <View style={{ paddingHorizontal: spacing.lg, marginTop: spacing.xxl }}>
          <Text style={[styles.sectionEyebrow, { color: colors.brandPrimary }]}>
            CURADORIA POR IA
          </Text>
          <Text style={[styles.sectionTitle, { color: colors.onSurface }]}>
            Faixas recomendadas
          </Text>
          <Text style={[styles.sectionSub, { color: colors.muted }]}>
            {b.tracks?.length ?? 0} matches do catálogo Sony Music
          </Text>
        </View>

        <View style={{ paddingHorizontal: spacing.lg, marginTop: spacing.lg, gap: spacing.sm }}>
          {b.tracks?.map((t, idx) => (
            <TouchableOpacity
              key={t.id}
              testID={`brief-track-${t.id}`}
              onPress={() => router.push(`/track/${t.id}`)}
              activeOpacity={0.85}
              style={[
                styles.trackRow,
                { backgroundColor: colors.surfaceSecondary, borderColor: colors.border },
              ]}
            >
              <Text style={[styles.trackRank, { color: colors.muted }]}>
                #{String(idx + 1).padStart(2, "0")}
              </Text>
              <Image source={{ uri: t.artwork_url }} style={styles.trackArt} contentFit="cover" />
              <View style={{ flex: 1 }}>
                <Text style={[styles.trackTitle, { color: colors.onSurface }]} numberOfLines={1}>
                  {t.title}
                </Text>
                <Text style={[styles.trackArtist, { color: colors.muted }]} numberOfLines={1}>
                  {t.artist} · {t.genre}
                </Text>
                <View style={styles.trackMoodRow}>
                  {t.mood.slice(0, 3).map((m) => (
                    <Text key={m} style={[styles.trackMood, { color: colors.onSurfaceTertiary }]}>
                      {m}
                    </Text>
                  ))}
                </View>
              </View>
              <ArrowRight color={colors.muted} size={18} strokeWidth={1.8} />
            </TouchableOpacity>
          ))}
        </View>
      </ScrollView>
    </View>
  );
}

function MetaCard({
  icon,
  label,
  value,
  accent,
}: {
  icon: React.ReactNode;
  label: string;
  value: string;
  accent?: string;
}) {
  const { colors } = useTheme();
  return (
    <View
      style={[
        styles.metaCard,
        { backgroundColor: colors.surfaceSecondary, borderColor: colors.border },
      ]}
    >
      <View style={styles.metaIcon}>{icon}</View>
      <Text style={[styles.metaLbl, { color: colors.muted }]}>{label.toUpperCase()}</Text>
      <Text style={[styles.metaVal, { color: accent ?? colors.onSurface }]} numberOfLines={1}>
        {value}
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1 },
  center: { flex: 1, justifyContent: "center", alignItems: "center" },
  header: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    paddingHorizontal: spacing.lg,
    paddingTop: 8,
  },
  backBtn: {
    width: 40,
    height: 40,
    borderRadius: 20,
    justifyContent: "center",
    alignItems: "center",
  },
  eyebrow: {
    fontSize: 10,
    fontWeight: "800",
    letterSpacing: 2,
    marginBottom: 6,
  },
  title: {
    fontSize: 30,
    fontWeight: "700",
    letterSpacing: -0.8,
    lineHeight: 34,
  },
  brief: {
    fontSize: 15,
    lineHeight: 22,
    marginTop: spacing.md,
    fontStyle: "italic",
  },
  metaWrap: {
    flexDirection: "row",
    flexWrap: "wrap",
    paddingHorizontal: spacing.lg,
    marginTop: spacing.xl,
    gap: spacing.md,
  },
  metaCard: {
    width: "47%",
    flexGrow: 1,
    borderWidth: StyleSheet.hairlineWidth,
    borderRadius: radius.md,
    padding: spacing.md,
  },
  metaIcon: { marginBottom: spacing.sm },
  metaLbl: { fontSize: 9, fontWeight: "800", letterSpacing: 1.2, marginBottom: 2 },
  metaVal: { fontSize: 15, fontWeight: "700" },

  sectionEyebrow: { fontSize: 10, fontWeight: "800", letterSpacing: 2, marginBottom: 4 },
  sectionTitle: { fontSize: 22, fontWeight: "700", letterSpacing: -0.4 },
  sectionSub: { fontSize: 12, marginTop: 4 },

  trackRow: {
    flexDirection: "row",
    alignItems: "center",
    padding: spacing.md,
    borderRadius: radius.md,
    borderWidth: StyleSheet.hairlineWidth,
    gap: spacing.md,
  },
  trackRank: { fontSize: 12, fontWeight: "800", letterSpacing: 1, width: 28 },
  trackArt: { width: 52, height: 52, borderRadius: 8 },
  trackTitle: { fontSize: 15, fontWeight: "700", letterSpacing: -0.2 },
  trackArtist: { fontSize: 12, marginTop: 2 },
  trackMoodRow: { flexDirection: "row", flexWrap: "wrap", gap: 6, marginTop: 6 },
  trackMood: { fontSize: 10, fontWeight: "600" },

  dealBtn: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 8,
    paddingVertical: 14,
    borderRadius: 999,
  },
  dealTxt: { fontSize: 14, fontWeight: "800", letterSpacing: 0.3 },
});
