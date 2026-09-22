import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  ActivityIndicator,
  Platform,
} from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { useQuery } from "@tanstack/react-query";
import { useLocalSearchParams, useRouter } from "expo-router";
import { Image } from "expo-image";
import { LinearGradient } from "expo-linear-gradient";
import { useEffect, useRef, useState } from "react";
import * as Haptics from "expo-haptics";
import {
  ChevronLeft,
  Play,
  Pause,
  DollarSign,
  ShieldCheck,
  AlertTriangle,
  Users,
  Scissors,
  Building2 as PlatformIcon,
} from "lucide-react-native";

import { api } from "@/src/api";
import { useTheme, spacing, radius } from "@/src/theme";
import { Waveform } from "@/src/components/Waveform";
import { StatusPill } from "@/src/components/StatusPill";

const CUTS: { label: string; sec: number }[] = [
  { label: "15s", sec: 15 },
  { label: "30s", sec: 30 },
  { label: "60s", sec: 60 },
];

function formatUSD(n: number) {
  if (n >= 1_000_000) return `$${(n / 1_000_000).toFixed(2)}M`;
  return `$${n.toLocaleString()}`;
}

function fmtDuration(s: number) {
  const m = Math.floor(s / 60);
  const sec = s % 60;
  return `${m}:${sec.toString().padStart(2, "0")}`;
}

export default function TrackDetail() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  const router = useRouter();

  const track = useQuery({ queryKey: ["track", id], queryFn: () => api.track(id!) });

  const [cut, setCut] = useState(30);
  const [playing, setPlaying] = useState(false);
  const [progress, setProgress] = useState(0);
  const raf = useRef<number | null>(null);
  const startRef = useRef<number>(0);

  useEffect(() => {
    if (!playing) {
      if (raf.current) cancelAnimationFrame(raf.current);
      return;
    }
    startRef.current = performance.now() - progress * cut * 1000;
    const tick = () => {
      const elapsed = (performance.now() - startRef.current) / 1000;
      const p = Math.min(1, elapsed / cut);
      setProgress(p);
      if (p >= 1) {
        setPlaying(false);
        setProgress(0);
        return;
      }
      raf.current = requestAnimationFrame(tick);
    };
    raf.current = requestAnimationFrame(tick);
    return () => {
      if (raf.current) cancelAnimationFrame(raf.current);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [playing, cut]);

  function togglePlay() {
    if (Platform.OS !== "web") Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Medium);
    setPlaying((p) => !p);
  }

  function pickCut(sec: number) {
    if (Platform.OS !== "web") Haptics.selectionAsync();
    setCut(sec);
    setProgress(0);
  }

  if (track.isLoading) {
    return (
      <View style={[styles.center, { backgroundColor: colors.surface }]}>
        <ActivityIndicator color={colors.brandPrimary} />
      </View>
    );
  }
  if (!track.data) {
    return (
      <View style={[styles.center, { backgroundColor: colors.surface }]}>
        <Text style={{ color: colors.muted }}>Track not found</Text>
      </View>
    );
  }
  const t = track.data;

  return (
    <View style={[styles.root, { backgroundColor: colors.surface }]} testID={`track-${t.id}`}>
      <ScrollView
        contentContainerStyle={{ paddingBottom: 140 }}
        showsVerticalScrollIndicator={false}
      >
        {/* Artwork hero */}
        <View style={styles.artWrap}>
          <Image
            source={{ uri: t.artwork_url }}
            style={StyleSheet.absoluteFillObject}
            contentFit="cover"
          />
          <LinearGradient
            colors={["rgba(3,3,3,0.5)", "transparent", "rgba(3,3,3,0.75)", colors.surface]}
            locations={[0, 0.25, 0.75, 1]}
            style={StyleSheet.absoluteFill}
          />
          <View style={[styles.topBar, { paddingTop: insets.top + 8 }]}>
            <TouchableOpacity
              testID="track-back"
              onPress={() => router.back()}
              style={[styles.backBtn, { backgroundColor: "rgba(255,255,255,0.08)" }]}
              activeOpacity={0.85}
            >
              <ChevronLeft color={colors.onSurface} size={22} strokeWidth={2} />
            </TouchableOpacity>
            <StatusPill kind={t.clearance_status} />
          </View>

          <View style={styles.artMeta}>
            <Text style={[styles.eyebrow, { color: colors.brandPrimary }]}>
              {t.genre.toUpperCase()} · {t.year}
            </Text>
            <Text style={[styles.title, { color: colors.onSurface }]} numberOfLines={2}>
              {t.title}
            </Text>
            <Text style={[styles.artist, { color: colors.muted }]}>{t.artist}</Text>
          </View>
        </View>

        {/* Description */}
        <View style={{ paddingHorizontal: spacing.lg, marginTop: spacing.lg }}>
          <Text style={[styles.desc, { color: colors.onSurfaceTertiary }]}>{t.description}</Text>
        </View>

        {/* Waveform + player */}
        <View
          style={[
            styles.playerWrap,
            { backgroundColor: colors.surfaceSecondary, borderColor: colors.border },
          ]}
        >
          <View style={styles.wfRow}>
            <Waveform
              bars={54}
              seed={parseInt(t.id.split("_")[1] ?? "1", 10) || 1}
              height={80}
              progress={progress}
              peakSec={t.peak_moment_sec}
              totalSec={t.duration_sec}
            />
          </View>
          <View style={styles.playerControls}>
            <View style={styles.timeCol}>
              <Text style={[styles.timeVal, { color: colors.onSurface }]}>
                {fmtDuration(Math.floor(progress * cut))}
              </Text>
              <Text style={[styles.timeLbl, { color: colors.muted }]}>
                / {fmtDuration(cut)}
              </Text>
            </View>
            <TouchableOpacity
              testID="play-toggle"
              onPress={togglePlay}
              activeOpacity={0.85}
              style={[styles.playBtn, { backgroundColor: colors.brandPrimary }]}
            >
              {playing ? (
                <Pause color={colors.onBrandPrimary} size={22} strokeWidth={2.2} />
              ) : (
                <Play color={colors.onBrandPrimary} size={22} strokeWidth={2.2} fill={colors.onBrandPrimary} />
              )}
            </TouchableOpacity>
            <View style={styles.bpmCol}>
              <Text style={[styles.bpmVal, { color: colors.onSurface }]}>{t.bpm}</Text>
              <Text style={[styles.bpmLbl, { color: colors.muted }]}>BPM · {t.key}</Text>
            </View>
          </View>

          {/* Auto-cut */}
          <View style={styles.cutHeader}>
            <Scissors color={colors.muted} size={13} strokeWidth={2} />
            <Text style={[styles.cutHeaderTxt, { color: colors.muted }]}>
              AUTO-CUT · Peak @ {fmtDuration(t.peak_moment_sec)}
            </Text>
          </View>
          <View style={styles.cutRow}>
            {CUTS.map((c) => {
              const active = cut === c.sec;
              return (
                <TouchableOpacity
                  key={c.sec}
                  testID={`cut-${c.sec}`}
                  onPress={() => pickCut(c.sec)}
                  activeOpacity={0.85}
                  style={[
                    styles.cutPill,
                    {
                      backgroundColor: active ? colors.brandPrimary : colors.brandTertiary,
                      borderColor: active ? colors.brandPrimary : "transparent",
                    },
                  ]}
                >
                  <Text
                    style={{
                      color: active ? colors.onBrandPrimary : colors.onBrandTertiary,
                      fontWeight: "800",
                      fontSize: 14,
                      letterSpacing: 0.4,
                    }}
                  >
                    {c.label}
                  </Text>
                </TouchableOpacity>
              );
            })}
          </View>
        </View>

        {/* Mood tags */}
        <View style={styles.tagsRow}>
          {t.mood.map((m) => (
            <View
              key={m}
              style={[
                styles.tag,
                { backgroundColor: colors.surfaceSecondary, borderColor: colors.border },
              ]}
            >
              <Text style={[styles.tagTxt, { color: colors.onSurfaceTertiary }]}>{m}</Text>
            </View>
          ))}
        </View>

        {/* Rights & clearance */}
        <View style={{ paddingHorizontal: spacing.lg, marginTop: spacing.xxl }}>
          <Text style={[styles.sectionTitle, { color: colors.onSurface }]}>Rights & Clearance</Text>
        </View>

        <View
          style={[
            styles.rightsCard,
            { backgroundColor: colors.surfaceSecondary, borderColor: colors.border },
          ]}
        >
          <RightsRow
            icon={<Users color={colors.muted} size={16} strokeWidth={2} />}
            label="Composers"
            value={t.composers.join(", ")}
          />
          <Divider />
          <RightsRow
            icon={<PlatformIcon color={colors.muted} size={16} strokeWidth={2} />}
            label="Publisher"
            value={t.publisher}
          />
          <Divider />
          <RightsRow
            icon={
              t.has_samples ? (
                <AlertTriangle color={colors.warning} size={16} strokeWidth={2} />
              ) : (
                <ShieldCheck color={colors.success} size={16} strokeWidth={2} />
              )
            }
            label="Samples"
            value={t.has_samples ? t.sample_info ?? "Contains samples" : "No samples — 100% original"}
          />
          <Divider />
          <RightsRow
            icon={<ShieldCheck color={colors.success} size={16} strokeWidth={2} />}
            label="Territories"
            value={t.territories_available.join(", ")}
          />
          <Divider />
          <RightsRow
            icon={<DollarSign color={colors.brandPrimary} size={16} strokeWidth={2} />}
            label="Base sync fee"
            value={formatUSD(t.base_price_usd)}
          />
        </View>

        {/* Trend snapshot */}
        <View style={{ paddingHorizontal: spacing.lg, marginTop: spacing.xxl }}>
          <Text style={[styles.sectionTitle, { color: colors.onSurface }]}>Cultural signal</Text>
        </View>
        <View style={styles.signalRow}>
          <SignalCell label="TikTok" value={t.tiktok_score} />
          <SignalCell label="Reels" value={t.reels_score} />
          <SignalCell label="Shorts" value={t.youtube_score} />
          <SignalCell label="Delta" text={t.trending_delta} accentColor={colors.success} />
        </View>
      </ScrollView>

      {/* Sticky footer CTAs */}
      <View
        style={[
          styles.footer,
          {
            paddingBottom: insets.bottom + 12,
            borderTopColor: colors.border,
            backgroundColor: "rgba(3,3,3,0.94)",
          },
        ]}
      >
        <TouchableOpacity
          testID="open-pitch"
          onPress={() => router.push(`/pitch/${t.id}`)}
          activeOpacity={0.85}
          style={[styles.pitchBtn, { borderColor: colors.border, backgroundColor: colors.surfaceSecondary }]}
        >
          <Text style={[styles.pitchTxt, { color: colors.onSurface }]}>✉︎ Pitch</Text>
        </TouchableOpacity>
        <TouchableOpacity
          testID="open-calculator"
          onPress={() => router.push(`/calculator/${t.id}?cut=${cut}`)}
          activeOpacity={0.88}
          style={[styles.ctaBtn, { backgroundColor: colors.brandPrimary }]}
        >
          <Text style={[styles.ctaTxt, { color: colors.onBrandPrimary }]}>
            Generate license quote
          </Text>
          <DollarSign color={colors.onBrandPrimary} size={18} strokeWidth={2.2} />
        </TouchableOpacity>
      </View>
    </View>
  );
}

function RightsRow({
  icon,
  label,
  value,
}: {
  icon: React.ReactNode;
  label: string;
  value: string;
}) {
  const { colors } = useTheme();
  return (
    <View style={styles.rightsRow}>
      <View style={styles.rightsIcon}>{icon}</View>
      <View style={{ flex: 1 }}>
        <Text style={[styles.rightsLbl, { color: colors.muted }]}>{label.toUpperCase()}</Text>
        <Text style={[styles.rightsVal, { color: colors.onSurface }]}>{value}</Text>
      </View>
    </View>
  );
}

function Divider() {
  const { colors } = useTheme();
  return <View style={[styles.divider, { backgroundColor: colors.border }]} />;
}

function SignalCell({
  label,
  value,
  text,
  accentColor,
}: {
  label: string;
  value?: number;
  text?: string;
  accentColor?: string;
}) {
  const { colors } = useTheme();
  return (
    <View
      style={[
        styles.signalCell,
        { backgroundColor: colors.surfaceSecondary, borderColor: colors.border },
      ]}
    >
      <Text style={[styles.signalLbl, { color: colors.muted }]}>{label.toUpperCase()}</Text>
      <Text
        style={[
          styles.signalVal,
          { color: accentColor ?? colors.onSurface },
        ]}
      >
        {text ?? value}
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1 },
  center: { flex: 1, justifyContent: "center", alignItems: "center" },

  artWrap: { height: 480, justifyContent: "flex-end" },
  topBar: {
    position: "absolute",
    top: 0,
    left: 0,
    right: 0,
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    paddingHorizontal: spacing.lg,
  },
  backBtn: {
    width: 40,
    height: 40,
    borderRadius: 20,
    justifyContent: "center",
    alignItems: "center",
  },
  artMeta: { padding: spacing.lg, gap: 4 },
  eyebrow: { fontSize: 10, fontWeight: "800", letterSpacing: 2 },
  title: { fontSize: 34, fontWeight: "700", letterSpacing: -1, lineHeight: 38 },
  artist: { fontSize: 15, marginTop: 4 },

  desc: { fontSize: 14, lineHeight: 22, fontStyle: "italic" },

  playerWrap: {
    marginHorizontal: spacing.lg,
    marginTop: spacing.xl,
    borderWidth: StyleSheet.hairlineWidth,
    borderRadius: radius.lg,
    padding: spacing.lg,
  },
  wfRow: { marginBottom: spacing.md },
  playerControls: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    marginTop: spacing.sm,
  },
  timeCol: { flex: 1 },
  timeVal: { fontSize: 24, fontWeight: "700", letterSpacing: -0.6 },
  timeLbl: { fontSize: 11, fontWeight: "600", marginTop: 2 },
  bpmCol: { flex: 1, alignItems: "flex-end" },
  bpmVal: { fontSize: 24, fontWeight: "700", letterSpacing: -0.6 },
  bpmLbl: { fontSize: 11, fontWeight: "600", marginTop: 2 },
  playBtn: {
    width: 56,
    height: 56,
    borderRadius: 28,
    justifyContent: "center",
    alignItems: "center",
  },
  cutHeader: {
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    marginTop: spacing.xl,
    marginBottom: spacing.md,
  },
  cutHeaderTxt: { fontSize: 10, fontWeight: "800", letterSpacing: 1.2 },
  cutRow: { flexDirection: "row", gap: spacing.sm },
  cutPill: {
    flex: 1,
    paddingVertical: 12,
    borderRadius: 999,
    borderWidth: 1,
    alignItems: "center",
  },

  tagsRow: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 6,
    paddingHorizontal: spacing.lg,
    marginTop: spacing.lg,
  },
  tag: {
    paddingHorizontal: 10,
    paddingVertical: 5,
    borderRadius: 999,
    borderWidth: StyleSheet.hairlineWidth,
  },
  tagTxt: { fontSize: 11, fontWeight: "600" },

  sectionTitle: { fontSize: 20, fontWeight: "700", letterSpacing: -0.4 },
  rightsCard: {
    marginHorizontal: spacing.lg,
    marginTop: spacing.md,
    borderWidth: StyleSheet.hairlineWidth,
    borderRadius: radius.lg,
    padding: spacing.md,
  },
  rightsRow: {
    flexDirection: "row",
    alignItems: "flex-start",
    padding: spacing.md,
    gap: spacing.md,
  },
  rightsIcon: { width: 24, height: 24, alignItems: "center", justifyContent: "center" },
  rightsLbl: { fontSize: 9, fontWeight: "800", letterSpacing: 1.2 },
  rightsVal: { fontSize: 14, fontWeight: "600", marginTop: 4, lineHeight: 20 },
  divider: { height: StyleSheet.hairlineWidth, marginHorizontal: spacing.md },

  signalRow: {
    flexDirection: "row",
    paddingHorizontal: spacing.lg,
    marginTop: spacing.md,
    gap: spacing.sm,
  },
  signalCell: {
    flex: 1,
    padding: spacing.md,
    borderRadius: radius.md,
    borderWidth: StyleSheet.hairlineWidth,
  },
  signalLbl: { fontSize: 9, fontWeight: "800", letterSpacing: 1.2, marginBottom: 6 },
  signalVal: { fontSize: 18, fontWeight: "700", letterSpacing: -0.3 },

  footer: {
    position: "absolute",
    left: 0,
    right: 0,
    bottom: 0,
    paddingHorizontal: spacing.lg,
    paddingTop: 12,
    borderTopWidth: StyleSheet.hairlineWidth,
    flexDirection: "row",
    gap: spacing.sm,
  },
  pitchBtn: {
    paddingVertical: 14,
    paddingHorizontal: 18,
    borderRadius: radius.pill,
    borderWidth: 1,
    justifyContent: "center",
    alignItems: "center",
  },
  pitchTxt: { fontSize: 13, fontWeight: "700", letterSpacing: 0.3 },
  ctaBtn: {
    flex: 1,
    flexDirection: "row",
    justifyContent: "center",
    alignItems: "center",
    paddingVertical: 14,
    borderRadius: radius.pill,
    gap: 8,
  },
  ctaTxt: { fontSize: 15, fontWeight: "700", letterSpacing: 0.3 },
});
