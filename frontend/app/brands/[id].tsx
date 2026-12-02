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
import { useEffect, useMemo, useState } from "react";
import { ChevronLeft, ArrowRight, Plus, X } from "lucide-react-native";

import { api, Track, BrandCategory } from "@/src/api";
import { useTheme, spacing, radius } from "@/src/theme";
import { StatusPill } from "@/src/components/StatusPill";
import { resolveMediaUrl } from "@/src/utils/media";

function formatBRL(n: number) {
  if (n >= 1_000_000) return `R$ ${(n / 1_000_000).toFixed(1)}M`.replace(".", ",");
  if (n >= 1_000) return `R$ ${(n / 1_000).toFixed(0)}k`;
  return `R$ ${n}`;
}

export default function BrandDetail() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  const router = useRouter();

  const brand = useQuery({ queryKey: ["brand", id], queryFn: () => api.brand(id!) });
  const allBrands = useQuery({ queryKey: ["brands"], queryFn: api.brands });

  const [combineWith, setCombineWith] = useState<string[]>([]);

  // Reset selections when brand changes
  useEffect(() => {
    setCombineWith([]);
  }, [id]);

  const activeBrands = useMemo(() => [id, ...combineWith].filter(Boolean) as string[], [
    id,
    combineWith,
  ]);

  const combinedTracks = useQuery({
    queryKey: ["tracks-multi", activeBrands],
    queryFn: () => api.tracksMulti(activeBrands, "all"),
    enabled: activeBrands.length > 1,
  });

  if (brand.isLoading || !brand.data) {
    return (
      <View style={[styles.center, { backgroundColor: colors.surface }]}>
        <ActivityIndicator color={colors.brandPrimary} />
      </View>
    );
  }

  const b = brand.data;
  const displayTracks: Track[] =
    activeBrands.length > 1 && combinedTracks.data ? combinedTracks.data : b.tracks;
  const displayCount = displayTracks.length;

  const otherBrands = (allBrands.data ?? []).filter((x) => x.id !== id);

  function toggle(bid: string) {
    setCombineWith((cw) => (cw.includes(bid) ? cw.filter((x) => x !== bid) : [...cw, bid]));
  }

  return (
    <View style={[styles.root, { backgroundColor: colors.surface }]} testID={`brand-page-${b.id}`}>
      <ScrollView
        contentContainerStyle={{ paddingTop: insets.top, paddingBottom: 140 }}
        showsVerticalScrollIndicator={false}
      >
        <View style={styles.header}>
          <TouchableOpacity
            testID="brand-back"
            onPress={() => router.back()}
            activeOpacity={0.85}
            style={[styles.backBtn, { backgroundColor: colors.surfaceSecondary }]}
          >
            <ChevronLeft color={colors.onSurface} size={22} strokeWidth={2} />
          </TouchableOpacity>
        </View>

        <View style={{ paddingHorizontal: spacing.lg, marginTop: spacing.md }}>
          <View style={styles.emojiRow}>
            <Text style={styles.emojiHero}>{b.emoji}</Text>
            {combineWith.map((cw) => {
              const other = otherBrands.find((x) => x.id === cw);
              if (!other) return null;
              return (
                <View
                  key={cw}
                  style={[styles.combinedEmoji, { borderColor: colors.brandPrimary }]}
                >
                  <Text style={{ fontSize: 22 }}>{other.emoji}</Text>
                </View>
              );
            })}
          </View>

          <Text style={[styles.eyebrow, { color: colors.brandPrimary }]}>
            {activeBrands.length > 1 ? `${activeBrands.length}-BRAND MATCH` : "BRAND CATEGORY"}
          </Text>
          <Text style={[styles.title, { color: colors.onSurface }]}>
            {b.label}
            {combineWith.length > 0 &&
              combineWith.map((cw) => {
                const other = otherBrands.find((x) => x.id === cw);
                return other ? ` × ${other.label}` : "";
              })}
          </Text>
          <Text style={[styles.hint, { color: colors.muted }]}>
            {activeBrands.length > 1
              ? "Tracks that fit every selected industry"
              : b.hint}
          </Text>

          <View style={styles.metaRow}>
            <View style={styles.metaCell}>
              <Text style={[styles.metaLbl, { color: colors.muted }]}>TRACKS</Text>
              <Text style={[styles.metaVal, { color: colors.onSurface }]}>{displayCount}</Text>
            </View>
            <View style={styles.metaCell}>
              <Text style={[styles.metaLbl, { color: colors.muted }]}>AVG. FEE</Text>
              <Text style={[styles.metaVal, { color: colors.brandPrimary }]}>
                {displayCount > 0
                  ? formatBRL(
                      Math.round(
                        displayTracks.reduce((a, t) => a + t.base_price_brl, 0) / displayCount,
                      ),
                    )
                  : "—"}
              </Text>
            </View>
            <View style={styles.metaCell}>
              <Text style={[styles.metaLbl, { color: colors.muted }]}>TOP TIKTOK</Text>
              <Text style={[styles.metaVal, { color: colors.success }]}>
                {displayCount > 0
                  ? displayTracks.reduce((a, t) => Math.max(a, t.tiktok_score), 0)
                  : "—"}
              </Text>
            </View>
          </View>
        </View>

        {/* Combine with row */}
        <View style={{ marginTop: spacing.xl }}>
          <Text style={[styles.combineLbl, { color: colors.muted }]}>COMBINE WITH…</Text>
          <ScrollView
            horizontal
            showsHorizontalScrollIndicator={false}
            contentContainerStyle={styles.combineRow}
            style={{ height: 56, flexGrow: 0, flexShrink: 0 }}
          >
            {otherBrands.map((ob) => {
              const active = combineWith.includes(ob.id);
              return (
                <TouchableOpacity
                  key={ob.id}
                  testID={`combine-${ob.id}`}
                  onPress={() => toggle(ob.id)}
                  activeOpacity={0.85}
                  style={[
                    styles.combineChip,
                    {
                      backgroundColor: active ? colors.brandPrimary : colors.surfaceSecondary,
                      borderColor: active ? colors.brandPrimary : colors.border,
                    },
                  ]}
                >
                  <Text style={{ fontSize: 14 }}>{ob.emoji}</Text>
                  <Text
                    style={[
                      styles.combineTxt,
                      { color: active ? colors.onBrandPrimary : colors.onSurfaceTertiary },
                    ]}
                  >
                    {ob.label}
                  </Text>
                  {active ? (
                    <X color={colors.onBrandPrimary} size={12} strokeWidth={2.2} />
                  ) : (
                    <Plus color={colors.muted} size={12} strokeWidth={2.2} />
                  )}
                </TouchableOpacity>
              );
            })}
          </ScrollView>
        </View>

        {displayCount === 0 && (
          <View style={styles.emptyState}>
            <Text style={{ color: colors.muted, textAlign: "center" }}>
              No tracks fit every selected industry.{"\n"}Try removing one.
            </Text>
          </View>
        )}

        <View style={{ paddingHorizontal: spacing.lg, marginTop: spacing.xl, gap: spacing.sm }}>
          {displayTracks
            .slice()
            .sort((a, x) => x.tiktok_score - a.tiktok_score)
            .map((t, idx) => (
              <TouchableOpacity
                key={t.id}
                testID={`brand-track-${t.id}`}
                onPress={() => router.push(`/track/${t.id}`)}
                activeOpacity={0.85}
                style={[
                  styles.trackRow,
                  { backgroundColor: colors.surfaceSecondary, borderColor: colors.border },
                ]}
              >
                <Text style={[styles.rank, { color: colors.muted }]}>
                  #{String(idx + 1).padStart(2, "0")}
                </Text>
                <Image source={{ uri: resolveMediaUrl(t.artwork_url) }} style={styles.art} contentFit="cover" />
                <View style={{ flex: 1 }}>
                  <View style={styles.trackTitleRow}>
                    <Text
                      style={[styles.trackTitle, { color: colors.onSurface }]}
                      numberOfLines={1}
                    >
                      {t.title}
                    </Text>
                    <StatusPill kind={t.clearance_status} />
                  </View>
                  <Text style={[styles.trackArtist, { color: colors.muted }]} numberOfLines={1}>
                    {t.artist} · {t.year} · {t.genre}
                  </Text>
                  <View style={styles.trackMoodRow}>
                    {t.mood.slice(0, 3).map((m) => (
                      <View
                        key={m}
                        style={[styles.moodChip, { backgroundColor: colors.brandTertiary }]}
                      >
                        <Text style={[styles.moodTxt, { color: colors.onBrandTertiary }]}>
                          {m}
                        </Text>
                      </View>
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

const styles = StyleSheet.create({
  root: { flex: 1 },
  center: { flex: 1, justifyContent: "center", alignItems: "center" },
  header: { paddingHorizontal: spacing.lg, paddingTop: 8 },
  backBtn: {
    width: 40,
    height: 40,
    borderRadius: 20,
    justifyContent: "center",
    alignItems: "center",
  },
  emojiRow: { flexDirection: "row", alignItems: "center", gap: 8 },
  emojiHero: { fontSize: 44 },
  combinedEmoji: {
    width: 40,
    height: 40,
    borderRadius: 20,
    borderWidth: 1.5,
    justifyContent: "center",
    alignItems: "center",
    marginTop: 4,
  },
  eyebrow: { fontSize: 10, fontWeight: "800", letterSpacing: 2, marginTop: spacing.md },
  title: { fontSize: 30, fontWeight: "700", letterSpacing: -0.6, marginTop: 6, lineHeight: 34 },
  hint: { fontSize: 13, marginTop: 6, lineHeight: 19 },
  metaRow: { flexDirection: "row", gap: spacing.md, marginTop: spacing.xl },
  metaCell: { flex: 1 },
  metaLbl: { fontSize: 9, fontWeight: "800", letterSpacing: 1.2, marginBottom: 4 },
  metaVal: { fontSize: 20, fontWeight: "700", letterSpacing: -0.4 },

  combineLbl: {
    fontSize: 10,
    fontWeight: "800",
    letterSpacing: 2,
    marginBottom: spacing.md,
    paddingHorizontal: spacing.lg,
  },
  combineRow: {
    paddingHorizontal: spacing.lg,
    gap: 8,
    alignItems: "center",
    height: 56,
  },
  combineChip: {
    flexShrink: 0,
    height: 36,
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    paddingHorizontal: 12,
    borderRadius: 999,
    borderWidth: 1,
  },
  combineTxt: { fontSize: 12, fontWeight: "700" },

  emptyState: {
    paddingHorizontal: spacing.lg,
    marginTop: spacing.xl,
  },

  trackRow: {
    flexDirection: "row",
    alignItems: "center",
    padding: spacing.md,
    borderRadius: radius.md,
    borderWidth: StyleSheet.hairlineWidth,
    gap: spacing.md,
  },
  rank: { fontSize: 12, fontWeight: "800", letterSpacing: 1, width: 28 },
  art: { width: 52, height: 52, borderRadius: 8 },
  trackTitleRow: { flexDirection: "row", alignItems: "center", gap: 8 },
  trackTitle: { fontSize: 15, fontWeight: "700", letterSpacing: -0.2, flexShrink: 1 },
  trackArtist: { fontSize: 12, marginTop: 2 },
  trackMoodRow: { flexDirection: "row", flexWrap: "wrap", gap: 5, marginTop: 6 },
  moodChip: { paddingHorizontal: 8, paddingVertical: 3, borderRadius: 999 },
  moodTxt: { fontSize: 10, fontWeight: "600" },
});
