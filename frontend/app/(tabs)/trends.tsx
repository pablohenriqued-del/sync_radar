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
import { LinearGradient } from "expo-linear-gradient";
import { Flame, TrendingUp } from "lucide-react-native";

import { api } from "@/src/api";
import { useTheme, spacing, radius } from "@/src/theme";
import { resolveMediaUrl } from "@/src/utils/media";

export default function TrendsScreen() {
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  const router = useRouter();
  const trends = useQuery({ queryKey: ["trends"], queryFn: api.trends });

  return (
    <View style={[styles.root, { backgroundColor: colors.surface }]} testID="trends-screen">
      <ScrollView
        contentContainerStyle={{
          paddingTop: insets.top,
          paddingBottom: 140,
        }}
        showsVerticalScrollIndicator={false}
      >
        <View style={{ paddingHorizontal: spacing.lg, marginTop: spacing.md }}>
          <View style={styles.headerRow}>
            <View style={[styles.iconChip, { backgroundColor: colors.brandTertiary }]}>
              <Flame color={colors.brandPrimary} size={18} strokeWidth={2} />
            </View>
            <Text style={[styles.eyebrow, { color: colors.brandPrimary }]}>TRENDS RADAR</Text>
          </View>
          <Text style={[styles.title, { color: colors.onSurface }]}>Heating up now</Text>
          <Text style={[styles.sub, { color: colors.muted }]}>
            Sony catalog tracks organically trending on TikTok, Reels and Shorts. Pitch first.
          </Text>
        </View>

        {trends.isLoading && (
          <ActivityIndicator color={colors.brandPrimary} style={{ marginTop: 40 }} />
        )}

        {/* Hero #1 */}
        {trends.data && trends.data[0] && (
          <TouchableOpacity
            testID={`trend-hero-${trends.data[0].id}`}
            onPress={() => router.push(`/track/${trends.data![0].id}`)}
            activeOpacity={0.88}
            style={[styles.hero, { marginTop: spacing.xl }]}
          >
            <Image
              source={{ uri: resolveMediaUrl(trends.data[0].artwork_url) }}
              style={StyleSheet.absoluteFillObject}
              contentFit="cover"
            />
            <LinearGradient
              colors={["transparent", "rgba(3,3,3,0.75)", "rgba(3,3,3,0.98)"]}
              style={StyleSheet.absoluteFill}
            />
            <View style={styles.heroBody}>
              <View
                style={[styles.rankBig, { backgroundColor: colors.brandPrimary }]}
              >
                <Text style={styles.rankBigTxt}>#1</Text>
              </View>
              <Text style={[styles.heroTitle, { color: colors.onSurface }]} numberOfLines={2}>
                {trends.data[0].title}
              </Text>
              <Text style={[styles.heroArtist, { color: colors.muted }]}>
                {trends.data[0].artist} · {trends.data[0].year} · {trends.data[0].genre}
              </Text>
              <View style={styles.heroStats}>
                <StatBadge label="TIKTOK" value={String(trends.data[0].tiktok_score)} accent={colors.brandPrimary} />
                <StatBadge label="REELS" value={String(trends.data[0].reels_score)} />
                <StatBadge label="SHORTS" value={String(trends.data[0].youtube_score)} />
                <View style={styles.deltaWrap}>
                  <TrendingUp color={colors.success} size={13} strokeWidth={2.2} />
                  <Text style={{ color: colors.success, fontWeight: "800", fontSize: 12 }}>
                    {trends.data[0].trending_delta}
                  </Text>
                </View>
              </View>
            </View>
          </TouchableOpacity>
        )}

        {/* Ranked list */}
        <View style={{ paddingHorizontal: spacing.lg, marginTop: spacing.xxl, gap: spacing.sm }}>
          {trends.data?.slice(1).map((t, idx) => (
            <TouchableOpacity
              key={t.id}
              testID={`trend-row-${t.id}`}
              onPress={() => router.push(`/track/${t.id}`)}
              activeOpacity={0.85}
              style={[
                styles.row,
                { backgroundColor: colors.surfaceSecondary, borderColor: colors.border },
              ]}
            >
              <Text style={[styles.rankTxt, { color: colors.muted }]}>
                #{String(idx + 2).padStart(2, "0")}
              </Text>
              <Image source={{ uri: resolveMediaUrl(t.artwork_url) }} style={styles.rowArt} contentFit="cover" />
              <View style={{ flex: 1 }}>
                <Text style={[styles.rowTitle, { color: colors.onSurface }]} numberOfLines={1}>
                  {t.title}
                </Text>
                <Text style={[styles.rowArtist, { color: colors.muted }]} numberOfLines={1}>
                  {t.artist} · {t.genre}
                </Text>
              </View>
              <View style={{ alignItems: "flex-end" }}>
                <Text style={{ color: colors.success, fontWeight: "800", fontSize: 13 }}>
                  {t.trending_delta}
                </Text>
                <Text style={[styles.rowTiktok, { color: colors.muted }]}>
                  TT · {t.tiktok_score}
                </Text>
              </View>
            </TouchableOpacity>
          ))}
        </View>
      </ScrollView>
    </View>
  );
}

function StatBadge({
  label,
  value,
  accent,
}: {
  label: string;
  value: string;
  accent?: string;
}) {
  const { colors } = useTheme();
  return (
    <View style={{ alignItems: "flex-start" }}>
      <Text style={{ color: colors.muted, fontSize: 9, fontWeight: "800", letterSpacing: 1 }}>
        {label}
      </Text>
      <Text
        style={{
          color: accent ?? colors.onSurface,
          fontSize: 16,
          fontWeight: "700",
          letterSpacing: -0.3,
        }}
      >
        {value}
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1 },
  headerRow: { flexDirection: "row", alignItems: "center", gap: 8, marginBottom: spacing.md },
  iconChip: {
    width: 32,
    height: 32,
    borderRadius: 8,
    justifyContent: "center",
    alignItems: "center",
  },
  eyebrow: { fontSize: 10, fontWeight: "800", letterSpacing: 2 },
  title: { fontSize: 32, fontWeight: "700", letterSpacing: -0.8 },
  sub: { fontSize: 13, marginTop: 6, lineHeight: 19 },

  hero: {
    marginHorizontal: spacing.lg,
    height: 380,
    borderRadius: radius.lg,
    overflow: "hidden",
    justifyContent: "flex-end",
  },
  heroBody: { padding: spacing.lg, gap: 6 },
  rankBig: {
    alignSelf: "flex-start",
    paddingHorizontal: 12,
    paddingVertical: 4,
    borderRadius: 999,
    marginBottom: spacing.sm,
  },
  rankBigTxt: { color: "#FFF", fontWeight: "900", fontSize: 13, letterSpacing: 1 },
  heroTitle: { fontSize: 30, fontWeight: "700", letterSpacing: -0.8, lineHeight: 34 },
  heroArtist: { fontSize: 13 },
  heroStats: {
    flexDirection: "row",
    alignItems: "flex-end",
    gap: 20,
    marginTop: spacing.lg,
  },
  deltaWrap: { flexDirection: "row", alignItems: "center", gap: 4, marginLeft: "auto" },

  row: {
    flexDirection: "row",
    alignItems: "center",
    borderWidth: StyleSheet.hairlineWidth,
    borderRadius: radius.md,
    padding: spacing.md,
    gap: spacing.md,
  },
  rankTxt: { fontSize: 12, fontWeight: "800", letterSpacing: 1, width: 30 },
  rowArt: { width: 44, height: 44, borderRadius: 8 },
  rowTitle: { fontSize: 14, fontWeight: "700", letterSpacing: -0.2 },
  rowArtist: { fontSize: 11, marginTop: 2 },
  rowTiktok: { fontSize: 10, marginTop: 2, letterSpacing: 0.4 },
});
