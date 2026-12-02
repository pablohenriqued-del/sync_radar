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
import { LinearGradient } from "expo-linear-gradient";
import { useState } from "react";
import {
  ChevronLeft,
  ShieldCheck,
  AlertTriangle,
  Users,
  Building2 as PlatformIcon,
  Briefcase,
  CircleDollarSign,
} from "lucide-react-native";

import { api } from "@/src/api";
import { useTheme, spacing, radius } from "@/src/theme";
import { Waveform } from "@/src/components/Waveform";
import { StatusPill } from "@/src/components/StatusPill";
import { AudioSnippet } from "@/src/components/AudioSnippet";
import { resolveMediaUrl } from "@/src/utils/media";

function formatBRL(n: number) {
  if (n >= 1_000_000) return `R$ ${(n / 1_000_000).toFixed(2).replace(".", ",")}M`;
  return `R$ ${n.toLocaleString("pt-BR")}`;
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
  const [playing, setPlaying] = useState(false);
  const [progress, setProgress] = useState(0);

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
        <Text style={{ color: colors.muted }}>Faixa não encontrada</Text>
      </View>
    );
  }
  const t = track.data;

  return (
    <View style={[styles.root, { backgroundColor: colors.surface }]} testID={`track-${t.id}`}>
      <ScrollView
        contentContainerStyle={{ paddingBottom: 150 }}
        showsVerticalScrollIndicator={false}
      >
        {/* Artwork hero */}
        <View style={styles.artWrap}>
          <Image
            source={{ uri: resolveMediaUrl(t.artwork_url) }}
            style={{ width: "100%", height: "100%" }}
            contentFit="cover"
            cachePolicy="memory-disk"
            recyclingKey={t.id}
            transition={200}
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
            <Text style={[styles.artist, { color: colors.muted }]}>
              {t.artist}
              {t.label ? ` · ${t.label}` : ""}
            </Text>
          </View>
        </View>

        {/* Description */}
        <View style={{ paddingHorizontal: spacing.lg, marginTop: spacing.lg }}>
          <Text style={[styles.desc, { color: colors.onSurfaceTertiary }]}>{t.description}</Text>
        </View>

        {/* Waveform + REAL audio player */}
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
          <AudioSnippet
            uri={resolveMediaUrl(t.preview_url)}
            peakSec={t.peak_moment_sec}
            snippetSec={15}
            onProgress={(p) => {
              setPlaying(p > 0);
              setProgress(p);
            }}
          />

          {/* Specs row */}
          <View style={styles.specsRow}>
            <SpecCell label="BPM" value={String(t.bpm)} />
            <SpecCell label="TOM" value={t.key} />
            <SpecCell label="DURAÇÃO" value={fmtDuration(t.duration_sec)} />
            <SpecCell label="PICO" value={`${t.peak_moment_sec}s`} />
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
          <Text style={[styles.sectionTitle, { color: colors.onSurface }]}>
            Direitos & Clearance
          </Text>
        </View>

        <View
          style={[
            styles.rightsCard,
            { backgroundColor: colors.surfaceSecondary, borderColor: colors.border },
          ]}
        >
          <RightsRow
            icon={<Users color={colors.muted} size={16} strokeWidth={2} />}
            label="Compositores"
            value={t.composers.join(", ")}
          />
          <Divider />
          <RightsRow
            icon={<PlatformIcon color={colors.muted} size={16} strokeWidth={2} />}
            label="Editora"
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
            label="Samples / interpolações"
            value={
              t.has_samples
                ? t.sample_info ?? "Contém samples"
                : "Sem samples — 100% original"
            }
          />
          <Divider />
          <RightsRow
            icon={<ShieldCheck color={colors.success} size={16} strokeWidth={2} />}
            label="Territórios disponíveis"
            value={t.territories_available.join(", ")}
          />
          <Divider />
          <RightsRow
            icon={<CircleDollarSign color={colors.brandPrimary} size={16} strokeWidth={2} />}
            label="Fee base de sync"
            value={formatBRL(t.base_price_brl)}
          />
        </View>

        {/* Trend snapshot */}
        <View style={{ paddingHorizontal: spacing.lg, marginTop: spacing.xxl }}>
          <Text style={[styles.sectionTitle, { color: colors.onSurface }]}>Sinal cultural</Text>
        </View>
        <View style={styles.signalRow}>
          <SignalCell label="TikTok" value={t.tiktok_score} />
          <SignalCell label="Reels" value={t.reels_score} />
          <SignalCell label="Shorts" value={t.youtube_score} />
          <SignalCell label="Tendência" text={t.trending_delta} accentColor={colors.success} />
        </View>
      </ScrollView>

      {/* Sticky footer CTA — "Adicionar ao Deal" (único caminho novo) */}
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
          testID="add-to-deal"
          onPress={() => router.push(`/deal-picker/${t.id}`)}
          activeOpacity={0.88}
          style={[styles.ctaBtn, { backgroundColor: colors.brandPrimary }]}
        >
          <Briefcase color={colors.onBrandPrimary} size={18} strokeWidth={2.2} />
          <Text style={[styles.ctaTxt, { color: colors.onBrandPrimary }]}>
            Adicionar ao Deal
          </Text>
        </TouchableOpacity>
      </View>
    </View>
  );
}

function SpecCell({ label, value }: { label: string; value: string }) {
  const { colors } = useTheme();
  return (
    <View style={{ flex: 1 }}>
      <Text style={[styles.specLbl, { color: colors.muted }]}>{label}</Text>
      <Text style={[styles.specVal, { color: colors.onSurface }]} numberOfLines={1}>
        {value}
      </Text>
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
      <Text style={[styles.signalVal, { color: accentColor ?? colors.onSurface }]}>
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

  specsRow: {
    flexDirection: "row",
    marginTop: spacing.lg,
    paddingTop: spacing.md,
    borderTopWidth: StyleSheet.hairlineWidth,
    borderTopColor: "rgba(255,255,255,0.06)",
    gap: spacing.sm,
  },
  specLbl: { fontSize: 9, fontWeight: "800", letterSpacing: 1.2, marginBottom: 4 },
  specVal: { fontSize: 14, fontWeight: "700" },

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
  },
  ctaBtn: {
    flexDirection: "row",
    justifyContent: "center",
    alignItems: "center",
    paddingVertical: 14,
    borderRadius: radius.pill,
    gap: 10,
  },
  ctaTxt: { fontSize: 15, fontWeight: "800", letterSpacing: 0.3 },
});
