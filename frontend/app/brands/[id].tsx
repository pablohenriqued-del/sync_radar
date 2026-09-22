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
import { ChevronLeft, ArrowRight } from "lucide-react-native";

import { api } from "@/src/api";
import { useTheme, spacing, radius } from "@/src/theme";
import { StatusPill } from "@/src/components/StatusPill";

function formatUSD(n: number) {
  if (n >= 1_000_000) return `$${(n / 1_000_000).toFixed(1)}M`;
  if (n >= 1_000) return `$${(n / 1_000).toFixed(0)}K`;
  return `$${n}`;
}

export default function BrandDetail() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  const router = useRouter();

  const brand = useQuery({ queryKey: ["brand", id], queryFn: () => api.brand(id!) });

  if (brand.isLoading || !brand.data) {
    return (
      <View style={[styles.center, { backgroundColor: colors.surface }]}>
        <ActivityIndicator color={colors.brandPrimary} />
      </View>
    );
  }
  const b = brand.data;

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
          <Text style={styles.emojiHero}>{b.emoji}</Text>
          <Text style={[styles.eyebrow, { color: colors.brandPrimary }]}>BRAND CATEGORY</Text>
          <Text style={[styles.title, { color: colors.onSurface }]}>{b.label}</Text>
          <Text style={[styles.hint, { color: colors.muted }]}>{b.hint}</Text>

          <View style={styles.metaRow}>
            <View style={styles.metaCell}>
              <Text style={[styles.metaLbl, { color: colors.muted }]}>TRACKS</Text>
              <Text style={[styles.metaVal, { color: colors.onSurface }]}>{b.track_count}</Text>
            </View>
            <View style={styles.metaCell}>
              <Text style={[styles.metaLbl, { color: colors.muted }]}>AVG. FEE</Text>
              <Text style={[styles.metaVal, { color: colors.brandPrimary }]}>
                {formatUSD(
                  Math.round(
                    b.tracks.reduce((a, t) => a + t.base_price_usd, 0) /
                      Math.max(1, b.tracks.length),
                  ),
                )}
              </Text>
            </View>
            <View style={styles.metaCell}>
              <Text style={[styles.metaLbl, { color: colors.muted }]}>TOP TIKTOK</Text>
              <Text style={[styles.metaVal, { color: colors.success }]}>
                {b.tracks.reduce((a, t) => Math.max(a, t.tiktok_score), 0)}
              </Text>
            </View>
          </View>
        </View>

        <View style={{ paddingHorizontal: spacing.lg, marginTop: spacing.xxl, gap: spacing.sm }}>
          {b.tracks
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
                <Image source={{ uri: t.artwork_url }} style={styles.art} contentFit="cover" />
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
  header: {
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
  emojiHero: { fontSize: 44 },
  eyebrow: { fontSize: 10, fontWeight: "800", letterSpacing: 2, marginTop: spacing.md },
  title: { fontSize: 32, fontWeight: "700", letterSpacing: -0.8, marginTop: 6 },
  hint: { fontSize: 13, marginTop: 6, lineHeight: 19 },

  metaRow: {
    flexDirection: "row",
    gap: spacing.md,
    marginTop: spacing.xl,
  },
  metaCell: { flex: 1 },
  metaLbl: { fontSize: 9, fontWeight: "800", letterSpacing: 1.2, marginBottom: 4 },
  metaVal: { fontSize: 20, fontWeight: "700", letterSpacing: -0.4 },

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
