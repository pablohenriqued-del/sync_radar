import {
  View,
  Text,
  ScrollView,
  StyleSheet,
  TouchableOpacity,
  ActivityIndicator,
  ImageBackground,
} from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { useQuery } from "@tanstack/react-query";
import { LinearGradient } from "expo-linear-gradient";
import { useRouter } from "expo-router";
import { Image } from "expo-image";
import { ArrowUpRight, TrendingUp, Zap, Users, FileText, Shield, Play } from "lucide-react-native";

import { api } from "@/src/api";
import { useTheme, spacing, radius } from "@/src/theme";
import { GlassCard } from "@/src/components/GlassCard";
import { StatusPill } from "@/src/components/StatusPill";
import { SonyMusicLogo } from "@/src/components/SonyMusicLogo";

function formatUSD(n: number) {
  if (n >= 1_000_000) return `$${(n / 1_000_000).toFixed(1)}M`;
  if (n >= 1_000) return `$${(n / 1_000).toFixed(0)}K`;
  return `$${n}`;
}

export default function RadarHome() {
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  const router = useRouter();

  const dashboard = useQuery({ queryKey: ["dashboard"], queryFn: api.dashboard });
  const trends = useQuery({ queryKey: ["trends"], queryFn: api.trends });
  const briefings = useQuery({ queryKey: ["briefings"], queryFn: api.briefings });
  const brands = useQuery({ queryKey: ["brands"], queryFn: api.brands });

  const loading = dashboard.isLoading || trends.isLoading || briefings.isLoading;

  return (
    <View style={[styles.root, { backgroundColor: colors.surface }]} testID="radar-home">
      <ScrollView
        contentContainerStyle={{
          paddingTop: insets.top,
          paddingBottom: 120,
        }}
        showsVerticalScrollIndicator={false}
      >
        {/* Hero */}
        <ImageBackground
          source={{
            uri: "https://images.pexels.com/photos/14212135/pexels-photo-14212135.jpeg",
          }}
          style={styles.hero}
          imageStyle={{ opacity: 0.6 }}
        >
          <LinearGradient
            colors={["rgba(3,3,3,0)", "rgba(3,3,3,0.55)", colors.surface]}
            locations={[0, 0.55, 1]}
            style={StyleSheet.absoluteFill}
          />
          <View
            style={[styles.sonyLogoWrap, { top: insets.top + spacing.md }]}
            pointerEvents="none"
          >
            <SonyMusicLogo size={44} color={colors.brandPrimary} compact />
          </View>
          <View style={styles.heroInner}>
            <View style={styles.brandRow}>
              <View style={[styles.brandDot, { backgroundColor: colors.brandPrimary }]} />
              <Text style={[styles.brandText, { color: colors.muted }]}>
                SYNC RADAR
              </Text>
            </View>
            <Text style={[styles.heroTitle, { color: colors.onSurface }]}>
              Every catalog{"\n"}moment,{" "}
              <Text style={{ color: colors.brandPrimary }}>found.</Text>
            </Text>
            <Text style={[styles.heroSub, { color: colors.muted }]}>
              Match briefings to Sony&apos;s catalog in seconds — not days.
            </Text>

            <TouchableOpacity
              testID="hero-cta-vibe"
              onPress={() => router.push("/(tabs)/search")}
              activeOpacity={0.85}
              style={[styles.heroCta, { backgroundColor: colors.brandPrimary }]}
            >
              <Text style={[styles.heroCtaText, { color: colors.onBrandPrimary }]}>
                Try Vibe Search
              </Text>
              <ArrowUpRight color={colors.onBrandPrimary} size={18} strokeWidth={2.2} />
            </TouchableOpacity>
          </View>
        </ImageBackground>

        {/* KPI row */}
        <View style={styles.kpiRow}>
          <KPICard
            icon={<Zap color={colors.brandPrimary} size={16} strokeWidth={2} />}
            label="Pipeline"
            value={dashboard.data ? formatUSD(dashboard.data.pipeline_value_usd) : "—"}
            testID="kpi-pipeline"
          />
          <KPICard
            icon={<Users color={colors.warning} size={16} strokeWidth={2} />}
            label="Urgent"
            value={dashboard.data ? String(dashboard.data.urgent) : "—"}
            testID="kpi-urgent"
          />
          <KPICard
            icon={<TrendingUp color={colors.success} size={16} strokeWidth={2} />}
            label="Catalog"
            value={dashboard.data ? String(dashboard.data.catalog_size) : "—"}
            testID="kpi-catalog"
          />
        </View>

        {/* Executive Showcase video */}
        <TouchableOpacity
          testID="open-showcase"
          onPress={() => router.push("/showcase")}
          activeOpacity={0.88}
          style={[
            styles.showcaseRow,
            { backgroundColor: colors.brandPrimary, borderColor: colors.brandPrimary },
          ]}
        >
          <View style={styles.showcaseIcon}>
            <Play color={colors.brandPrimary} size={14} strokeWidth={2.4} fill={colors.brandPrimary} />
          </View>
          <View style={{ flex: 1 }}>
            <Text style={styles.showcaseEyebrow}>EXECUTIVE SHOWCASE · 2 MIN</Text>
            <Text style={styles.showcaseTitle}>
              Veja o Sync Radar em um vídeo
            </Text>
            <Text style={styles.showcaseSub}>
              20 cenas narradas · baixar deck em PPTX
            </Text>
          </View>
          <ArrowUpRight color="#FFFFFF" size={20} strokeWidth={2.4} />
        </TouchableOpacity>

        {/* Business case entry point */}
        <TouchableOpacity
          testID="open-docs"
          onPress={() => router.push("/docs")}
          activeOpacity={0.88}
          style={[
            styles.docsRow,
            { backgroundColor: colors.surfaceSecondary, borderColor: colors.border, marginTop: spacing.md },
          ]}
        >
          <View style={[styles.docsIcon, { backgroundColor: colors.brandTertiary }]}>
            <FileText color={colors.brandPrimary} size={18} strokeWidth={2} />
          </View>
          <View style={{ flex: 1 }}>
            <Text style={[styles.docsEyebrow, { color: colors.brandPrimary }]}>
              BUSINESS CASE
            </Text>
            <Text style={[styles.docsTitle, { color: colors.onSurface }]}>
              Specs técnica & comercial
            </Text>
            <Text style={[styles.docsSub, { color: colors.muted }]}>
              Ler no app · exportar em PDF ou PPTX
            </Text>
          </View>
          <ArrowUpRight color={colors.muted} size={20} strokeWidth={2} />
        </TouchableOpacity>

        {/* Clearance portal entry point */}
        <TouchableOpacity
          testID="open-clearance"
          onPress={() => router.push("/clearance")}
          activeOpacity={0.88}
          style={[
            styles.docsRow,
            { backgroundColor: colors.surfaceSecondary, borderColor: colors.border, marginTop: spacing.md },
          ]}
        >
          <View style={[styles.docsIcon, { backgroundColor: colors.brandTertiary }]}>
            <Shield color={colors.brandPrimary} size={18} strokeWidth={2} />
          </View>
          <View style={{ flex: 1 }}>
            <Text style={[styles.docsEyebrow, { color: colors.brandPrimary }]}>
              CLEARANCE PORTAL
            </Text>
            <Text style={[styles.docsTitle, { color: colors.onSurface }]}>
              Direitos & conflitos
            </Text>
            <Text style={[styles.docsSub, { color: colors.muted }]}>
              Samples · territórios · pendências jurídicas
            </Text>
          </View>
          <ArrowUpRight color={colors.muted} size={20} strokeWidth={2} />
        </TouchableOpacity>

        {/* Trending on TikTok */}
        <SectionHeader
          eyebrow="RADAR"
          title="Heating up on TikTok"
          subtitle="Catalog tracks trending organically — pitch before the competition"
        />
        <ScrollView
          horizontal
          showsHorizontalScrollIndicator={false}
          contentContainerStyle={{ paddingHorizontal: spacing.lg, gap: spacing.md }}
        >
          {loading && <ActivityIndicator color={colors.brandPrimary} />}
          {trends.data?.slice(0, 8).map((t) => (
            <TouchableOpacity
              testID={`trend-card-${t.id}`}
              key={t.id}
              onPress={() => router.push(`/track/${t.id}`)}
              activeOpacity={0.85}
              style={styles.trendCard}
            >
              <Image
                source={{ uri: t.artwork_url }}
                style={styles.trendArt}
                contentFit="cover"
              />
              <LinearGradient
                colors={["transparent", "rgba(3,3,3,0.92)"]}
                style={StyleSheet.absoluteFill}
              />
              <View style={styles.trendBadge}>
                <Text style={[styles.trendDelta, { color: colors.success }]}>
                  {t.trending_delta}
                </Text>
              </View>
              <View style={styles.trendMeta}>
                <Text
                  style={[styles.trendTitle, { color: colors.onSurface }]}
                  numberOfLines={1}
                >
                  {t.title}
                </Text>
                <Text
                  style={[styles.trendArtist, { color: colors.muted }]}
                  numberOfLines={1}
                >
                  {t.artist} · {t.year}
                </Text>
              </View>
            </TouchableOpacity>
          ))}
        </ScrollView>

        {/* Browse by Brand */}
        <SectionHeader
          eyebrow="MATCH BY BRAND"
          title="Browse by industry"
          subtitle="Every track is tagged for the brand categories it fits best"
        />
        <View style={styles.brandGrid}>
          {brands.data?.map((b) => (
            <TouchableOpacity
              key={b.id}
              testID={`brand-${b.id}`}
              onPress={() => router.push(`/brands/${b.id}`)}
              activeOpacity={0.85}
              style={[
                styles.brandTile,
                { backgroundColor: colors.surfaceSecondary, borderColor: colors.border },
              ]}
            >
              <Text style={styles.brandEmoji}>{b.emoji}</Text>
              <Text style={[styles.brandLabel, { color: colors.onSurface }]} numberOfLines={1}>
                {b.label}
              </Text>
              <Text style={[styles.brandCount, { color: colors.brandPrimary }]}>
                {b.track_count} tracks
              </Text>
            </TouchableOpacity>
          ))}
        </View>

        {/* Hot Briefings */}
        <SectionHeader
          eyebrow="INBOX"
          title="Hot briefings"
          subtitle="Active client requests waiting on your team"
        />
        <View style={{ paddingHorizontal: spacing.lg, gap: spacing.md }}>
          {briefings.data?.slice(0, 4).map((b) => (
            <TouchableOpacity
              testID={`briefing-row-${b.id}`}
              key={b.id}
              onPress={() => router.push(`/briefing/${b.id}`)}
              activeOpacity={0.85}
              style={[
                styles.briefRow,
                { backgroundColor: colors.surfaceSecondary, borderColor: colors.border },
              ]}
            >
              <View style={{ flex: 1 }}>
                <View style={styles.briefTop}>
                  <Text style={[styles.briefClient, { color: colors.muted }]}>
                    {b.client}
                  </Text>
                  <StatusPill kind={b.status} />
                </View>
                <Text style={[styles.briefProject, { color: colors.onSurface }]} numberOfLines={1}>
                  {b.project}
                </Text>
                <Text style={[styles.briefText, { color: colors.onSurfaceTertiary }]} numberOfLines={2}>
                  {b.brief}
                </Text>
                <View style={styles.briefFoot}>
                  <Text style={[styles.briefBudget, { color: colors.brandPrimary }]}>
                    {formatUSD(b.budget_usd)}
                  </Text>
                  <Text style={[styles.briefMeta, { color: colors.muted }]}>
                    · {b.media} · {b.territory}
                  </Text>
                </View>
              </View>
            </TouchableOpacity>
          ))}
        </View>
      </ScrollView>
    </View>
  );
}

function KPICard({
  icon,
  label,
  value,
  testID,
}: {
  icon: React.ReactNode;
  label: string;
  value: string;
  testID?: string;
}) {
  const { colors } = useTheme();
  return (
    <View
      testID={testID}
      style={[
        styles.kpi,
        { backgroundColor: colors.surfaceSecondary, borderColor: colors.border },
      ]}
    >
      <View style={styles.kpiIcon}>{icon}</View>
      <Text style={[styles.kpiValue, { color: colors.onSurface }]}>{value}</Text>
      <Text style={[styles.kpiLabel, { color: colors.muted }]}>{label}</Text>
    </View>
  );
}

function SectionHeader({
  eyebrow,
  title,
  subtitle,
}: {
  eyebrow: string;
  title: string;
  subtitle: string;
}) {
  const { colors } = useTheme();
  return (
    <View style={{ paddingHorizontal: spacing.lg, marginTop: spacing.xxl, marginBottom: spacing.lg }}>
      <Text style={[styles.eyebrow, { color: colors.brandPrimary }]}>{eyebrow}</Text>
      <Text style={[styles.sectionTitle, { color: colors.onSurface }]}>{title}</Text>
      <Text style={[styles.sectionSub, { color: colors.muted }]}>{subtitle}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1 },
  hero: {
    height: 380,
    justifyContent: "flex-end",
  },
  heroInner: {
    paddingHorizontal: spacing.lg,
    paddingBottom: spacing.xxl,
  },
  brandRow: {
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
    marginBottom: spacing.md,
  },
  brandDot: { width: 8, height: 8, borderRadius: 4 },
  brandText: {
    fontSize: 10,
    fontWeight: "800",
    letterSpacing: 2,
  },
  sonyLogoWrap: {
    position: "absolute",
    right: spacing.lg,
    alignItems: "center",
    zIndex: 5,
  },
  sonyDivider: {
    width: 1,
    height: 12,
    backgroundColor: "rgba(255,255,255,0.25)",
    marginHorizontal: 4,
  },
  sonyMark: {
    color: "#FFFFFF",
    fontSize: 15,
    fontWeight: "900",
    letterSpacing: 4,
    fontFamily: "Georgia",
  },
  heroTitle: {
    fontSize: 42,
    lineHeight: 46,
    fontWeight: "700",
    letterSpacing: -1.2,
  },
  heroSub: {
    fontSize: 15,
    marginTop: spacing.md,
    lineHeight: 22,
    maxWidth: 340,
  },
  heroCta: {
    flexDirection: "row",
    alignItems: "center",
    alignSelf: "flex-start",
    marginTop: spacing.xl,
    paddingHorizontal: spacing.lg,
    paddingVertical: 12,
    borderRadius: radius.pill,
    gap: 6,
  },
  heroCtaText: { fontSize: 14, fontWeight: "700", letterSpacing: 0.3 },

  kpiRow: {
    flexDirection: "row",
    paddingHorizontal: spacing.lg,
    gap: spacing.md,
    marginTop: spacing.xl,
  },
  kpi: {
    flex: 1,
    borderWidth: StyleSheet.hairlineWidth,
    borderRadius: radius.lg,
    padding: spacing.lg,
  },
  kpiIcon: { marginBottom: spacing.md },
  kpiValue: {
    fontSize: 22,
    fontWeight: "700",
    letterSpacing: -0.6,
  },
  kpiLabel: {
    fontSize: 10,
    fontWeight: "700",
    letterSpacing: 1.2,
    marginTop: 2,
    textTransform: "uppercase",
  },

  eyebrow: {
    fontSize: 10,
    fontWeight: "800",
    letterSpacing: 2,
    marginBottom: 6,
  },
  sectionTitle: {
    fontSize: 24,
    fontWeight: "700",
    letterSpacing: -0.6,
  },
  sectionSub: {
    fontSize: 13,
    marginTop: 4,
    lineHeight: 18,
  },

  trendCard: {
    width: 168,
    height: 224,
    borderRadius: radius.lg,
    overflow: "hidden",
    justifyContent: "flex-end",
  },
  trendArt: {
    ...StyleSheet.absoluteFillObject,
    borderRadius: radius.lg,
  },
  trendBadge: {
    position: "absolute",
    top: 10,
    left: 10,
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: 999,
    backgroundColor: "rgba(0,0,0,0.6)",
  },
  trendDelta: { fontSize: 11, fontWeight: "800" },
  trendMeta: { padding: spacing.md },
  trendTitle: { fontSize: 15, fontWeight: "700", letterSpacing: -0.3 },
  trendArtist: { fontSize: 12, marginTop: 2 },

  briefRow: {
    borderWidth: StyleSheet.hairlineWidth,
    borderRadius: radius.lg,
    padding: spacing.lg,
  },
  briefTop: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    marginBottom: 6,
  },
  briefClient: {
    fontSize: 11,
    fontWeight: "700",
    letterSpacing: 1.2,
    textTransform: "uppercase",
  },
  briefProject: {
    fontSize: 17,
    fontWeight: "700",
    letterSpacing: -0.3,
    marginBottom: 6,
  },
  briefText: { fontSize: 13, lineHeight: 19 },
  briefFoot: { flexDirection: "row", alignItems: "center", marginTop: spacing.md },
  briefBudget: { fontSize: 15, fontWeight: "800", letterSpacing: -0.2 },
  briefMeta: { fontSize: 12, marginLeft: 6 },

  brandGrid: {
    flexDirection: "row",
    flexWrap: "wrap",
    paddingHorizontal: spacing.lg,
    gap: spacing.sm,
  },
  brandTile: {
    width: "31.5%",
    borderWidth: StyleSheet.hairlineWidth,
    borderRadius: radius.md,
    padding: spacing.md,
    minHeight: 96,
    justifyContent: "space-between",
  },
  brandEmoji: { fontSize: 20, marginBottom: 6 },
  brandLabel: { fontSize: 12, fontWeight: "700", letterSpacing: -0.2 },
  brandCount: {
    fontSize: 10,
    fontWeight: "800",
    letterSpacing: 0.8,
    marginTop: 4,
    textTransform: "uppercase",
  },

  docsRow: {
    flexDirection: "row",
    alignItems: "center",
    gap: spacing.md,
    marginHorizontal: spacing.lg,
    marginTop: spacing.xl,
    padding: spacing.lg,
    borderRadius: radius.lg,
    borderWidth: StyleSheet.hairlineWidth,
  },
  docsIcon: {
    width: 40,
    height: 40,
    borderRadius: 10,
    justifyContent: "center",
    alignItems: "center",
  },
  docsEyebrow: { fontSize: 10, fontWeight: "800", letterSpacing: 2 },
  docsTitle: { fontSize: 16, fontWeight: "700", letterSpacing: -0.3, marginTop: 4 },
  docsSub: { fontSize: 12, marginTop: 2 },

  showcaseRow: {
    flexDirection: "row",
    alignItems: "center",
    gap: spacing.md,
    marginHorizontal: spacing.lg,
    marginTop: spacing.xl,
    padding: spacing.lg,
    borderRadius: radius.lg,
    borderWidth: 1,
  },
  showcaseIcon: {
    width: 36,
    height: 36,
    borderRadius: 18,
    justifyContent: "center",
    alignItems: "center",
    backgroundColor: "rgba(255,255,255,0.95)",
  },
  showcaseEyebrow: {
    color: "rgba(255,255,255,0.8)",
    fontSize: 10,
    fontWeight: "800",
    letterSpacing: 2,
  },
  showcaseTitle: {
    color: "#FFFFFF",
    fontSize: 16,
    fontWeight: "800",
    letterSpacing: -0.3,
    marginTop: 4,
  },
  showcaseSub: {
    color: "rgba(255,255,255,0.88)",
    fontSize: 12,
    marginTop: 2,
    letterSpacing: 0.1,
  },
});
