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
import { useEffect, useMemo, useState } from "react";
import { BlurView } from "expo-blur";
import * as Haptics from "expo-haptics";
import { ChevronLeft, CheckCircle2 } from "lucide-react-native";

import { api, LicenseQuote } from "@/src/api";
import { useTheme, spacing, radius } from "@/src/theme";

const TERRITORIES = [
  { id: "worldwide", label: "Worldwide" },
  { id: "north-america", label: "N. America" },
  { id: "europe", label: "Europe" },
  { id: "latin-america", label: "LATAM" },
  { id: "asia-pacific", label: "APAC" },
  { id: "single-country", label: "Single country" },
] as const;

const MEDIAS = [
  { id: "tv", label: "TV" },
  { id: "cinema", label: "Cinema" },
  { id: "digital", label: "Digital" },
  { id: "social", label: "Social" },
  { id: "streaming", label: "Streaming" },
  { id: "in-store", label: "In-store" },
  { id: "game", label: "Game" },
] as const;

const DURATIONS = [
  { m: 3, label: "3mo" },
  { m: 6, label: "6mo" },
  { m: 12, label: "1yr" },
  { m: 24, label: "2yr" },
  { m: 60, label: "5yr" },
] as const;

const EXCLUSIVITIES = [
  { id: "non-exclusive", label: "Non-exclusive" },
  { id: "category-exclusive", label: "Category" },
  { id: "fully-exclusive", label: "Fully exclusive" },
] as const;

function formatUSD(n: number) {
  if (n >= 1_000_000) return `$${(n / 1_000_000).toFixed(2)}M`;
  return `$${n.toLocaleString()}`;
}

export default function LicenseCalculator() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  const router = useRouter();

  const track = useQuery({ queryKey: ["track", id], queryFn: () => api.track(id!) });

  const [territory, setTerritory] = useState<(typeof TERRITORIES)[number]["id"]>("worldwide");
  const [media, setMedia] = useState<(typeof MEDIAS)[number]["id"]>("digital");
  const [duration, setDuration] = useState<number>(12);
  const [exclusivity, setExclusivity] =
    useState<(typeof EXCLUSIVITIES)[number]["id"]>("non-exclusive");

  const [quote, setQuote] = useState<LicenseQuote | null>(null);
  const [loadingQuote, setLoadingQuote] = useState(false);
  const [finalized, setFinalized] = useState(false);

  useEffect(() => {
    if (!id) return;
    let cancelled = false;
    setLoadingQuote(true);
    api
      .licenseQuote({
        track_id: id,
        territory,
        media,
        duration_months: duration,
        exclusivity,
      })
      .then((q) => {
        if (!cancelled) setQuote(q);
      })
      .finally(() => {
        if (!cancelled) setLoadingQuote(false);
      });
    return () => {
      cancelled = true;
    };
  }, [id, territory, media, duration, exclusivity]);

  function change<T>(setter: (v: T) => void, val: T) {
    if (Platform.OS !== "web") Haptics.selectionAsync();
    setter(val);
  }

  const t = track.data;

  return (
    <View style={[styles.root, { backgroundColor: colors.surface }]} testID="license-calculator">
      <View style={[styles.header, { paddingTop: insets.top + spacing.sm }]}>
        <TouchableOpacity
          testID="calc-back"
          onPress={() => router.back()}
          activeOpacity={0.8}
          style={[styles.backBtn, { backgroundColor: colors.surfaceSecondary }]}
        >
          <ChevronLeft color={colors.onSurface} size={22} strokeWidth={2} />
        </TouchableOpacity>
        <View style={{ flex: 1 }}>
          <Text style={[styles.eyebrow, { color: colors.brandPrimary }]}>LICENSE CALCULATOR</Text>
          <Text style={[styles.title, { color: colors.onSurface }]} numberOfLines={1}>
            {t?.title ?? "…"}
          </Text>
        </View>
      </View>

      <ScrollView
        contentContainerStyle={{
          paddingBottom: 200,
          paddingHorizontal: spacing.lg,
        }}
        showsVerticalScrollIndicator={false}
      >
        {/* Big price */}
        <View
          style={[
            styles.priceCard,
            { backgroundColor: colors.surfaceSecondary, borderColor: colors.border },
          ]}
        >
          <Text style={[styles.priceLbl, { color: colors.muted }]}>ESTIMATED SYNC FEE</Text>
          {loadingQuote || !quote ? (
            <ActivityIndicator color={colors.brandPrimary} style={{ marginTop: spacing.md }} />
          ) : (
            <>
              <Text style={[styles.priceBig, { color: colors.onSurface }]}>
                {formatUSD(quote.mid_usd)}
              </Text>
              <Text style={[styles.priceRange, { color: colors.muted }]}>
                Range: {formatUSD(quote.low_usd)} – {formatUSD(quote.high_usd)}
              </Text>
              <View style={styles.multRow}>
                <View style={styles.multCell}>
                  <Text style={[styles.multLbl, { color: colors.muted }]}>TERRITORY</Text>
                  <Text style={[styles.multVal, { color: colors.onSurface }]}>
                    ×{quote.breakdown.territory.toFixed(2)}
                  </Text>
                </View>
                <View style={styles.multCell}>
                  <Text style={[styles.multLbl, { color: colors.muted }]}>MEDIA</Text>
                  <Text style={[styles.multVal, { color: colors.onSurface }]}>
                    ×{quote.breakdown.media.toFixed(2)}
                  </Text>
                </View>
                <View style={styles.multCell}>
                  <Text style={[styles.multLbl, { color: colors.muted }]}>TERM</Text>
                  <Text style={[styles.multVal, { color: colors.onSurface }]}>
                    ×{quote.breakdown.duration.toFixed(2)}
                  </Text>
                </View>
                <View style={styles.multCell}>
                  <Text style={[styles.multLbl, { color: colors.muted }]}>EXCLU.</Text>
                  <Text style={[styles.multVal, { color: colors.onSurface }]}>
                    ×{quote.breakdown.exclusivity.toFixed(2)}
                  </Text>
                </View>
              </View>
            </>
          )}
        </View>

        {/* Territory */}
        <Group label="Territory">
          <ChipRow
            options={TERRITORIES}
            selected={territory}
            onSelect={(v) => change(setTerritory, v)}
            testPrefix="terr"
          />
        </Group>

        {/* Media */}
        <Group label="Media">
          <ChipRow
            options={MEDIAS}
            selected={media}
            onSelect={(v) => change(setMedia, v)}
            testPrefix="media"
          />
        </Group>

        {/* Duration segmented */}
        <Group label="Duration">
          <View style={styles.segWrap}>
            {DURATIONS.map((d) => {
              const active = d.m === duration;
              return (
                <TouchableOpacity
                  key={d.m}
                  testID={`dur-${d.m}`}
                  onPress={() => change(setDuration, d.m)}
                  activeOpacity={0.85}
                  style={[
                    styles.segBtn,
                    {
                      backgroundColor: active ? colors.brandPrimary : colors.surfaceSecondary,
                      borderColor: active ? colors.brandPrimary : colors.border,
                    },
                  ]}
                >
                  <Text
                    style={{
                      color: active ? colors.onBrandPrimary : colors.onSurfaceTertiary,
                      fontWeight: "700",
                      fontSize: 13,
                    }}
                  >
                    {d.label}
                  </Text>
                </TouchableOpacity>
              );
            })}
          </View>
        </Group>

        {/* Exclusivity */}
        <Group label="Exclusivity">
          <View style={styles.segWrap}>
            {EXCLUSIVITIES.map((e) => {
              const active = e.id === exclusivity;
              return (
                <TouchableOpacity
                  key={e.id}
                  testID={`excl-${e.id}`}
                  onPress={() => change(setExclusivity, e.id)}
                  activeOpacity={0.85}
                  style={[
                    styles.segBtn,
                    {
                      backgroundColor: active ? colors.brandPrimary : colors.surfaceSecondary,
                      borderColor: active ? colors.brandPrimary : colors.border,
                    },
                  ]}
                >
                  <Text
                    style={{
                      color: active ? colors.onBrandPrimary : colors.onSurfaceTertiary,
                      fontWeight: "700",
                      fontSize: 12,
                    }}
                  >
                    {e.label}
                  </Text>
                </TouchableOpacity>
              );
            })}
          </View>
        </Group>
      </ScrollView>

      {/* Sticky glass footer */}
      <View style={[styles.footer, { paddingBottom: insets.bottom + 12 }]}>
        <BlurView tint="dark" intensity={70} style={StyleSheet.absoluteFill} />
        <View style={{ ...StyleSheet.absoluteFillObject, backgroundColor: "rgba(3,3,3,0.6)" }} />
        <View style={styles.footerInner}>
          <View style={{ flex: 1 }}>
            <Text style={[styles.footLbl, { color: colors.muted }]}>QUOTE</Text>
            <Text style={[styles.footVal, { color: colors.onSurface }]}>
              {quote ? formatUSD(quote.mid_usd) : "…"}
            </Text>
          </View>
          <TouchableOpacity
            testID="finalize-deal"
            onPress={() => {
              if (Platform.OS !== "web") Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
              setFinalized(true);
              setTimeout(() => setFinalized(false), 2400);
            }}
            activeOpacity={0.88}
            style={[styles.finalize, { backgroundColor: colors.brandPrimary }]}
          >
            {finalized ? (
              <>
                <CheckCircle2 color={colors.onBrandPrimary} size={18} strokeWidth={2.2} />
                <Text style={[styles.finalizeTxt, { color: colors.onBrandPrimary }]}>
                  Quote sent
                </Text>
              </>
            ) : (
              <Text style={[styles.finalizeTxt, { color: colors.onBrandPrimary }]}>
                Finalize deal
              </Text>
            )}
          </TouchableOpacity>
        </View>
      </View>
    </View>
  );
}

function Group({ label, children }: { label: string; children: React.ReactNode }) {
  const { colors } = useTheme();
  return (
    <View style={{ marginTop: spacing.xxl }}>
      <Text style={[styles.groupLbl, { color: colors.muted }]}>{label.toUpperCase()}</Text>
      {children}
    </View>
  );
}

function ChipRow<T extends string>({
  options,
  selected,
  onSelect,
  testPrefix,
}: {
  options: readonly { id: T; label: string }[];
  selected: T;
  onSelect: (v: T) => void;
  testPrefix: string;
}) {
  const { colors } = useTheme();
  return (
    <ScrollView
      horizontal
      showsHorizontalScrollIndicator={false}
      contentContainerStyle={{ gap: 8, paddingRight: 16 }}
    >
      {options.map((o) => {
        const active = o.id === selected;
        return (
          <TouchableOpacity
            key={o.id}
            testID={`${testPrefix}-${o.id}`}
            onPress={() => onSelect(o.id)}
            activeOpacity={0.85}
            style={{
              flexShrink: 0,
              height: 36,
              paddingHorizontal: 14,
              justifyContent: "center",
              borderRadius: 999,
              borderWidth: 1,
              backgroundColor: active ? colors.brandPrimary : colors.surfaceSecondary,
              borderColor: active ? colors.brandPrimary : colors.border,
            }}
          >
            <Text
              style={{
                color: active ? colors.onBrandPrimary : colors.onSurfaceTertiary,
                fontWeight: "700",
                fontSize: 12,
                letterSpacing: 0.3,
              }}
            >
              {o.label}
            </Text>
          </TouchableOpacity>
        );
      })}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1 },
  header: {
    flexDirection: "row",
    alignItems: "center",
    gap: spacing.md,
    paddingHorizontal: spacing.lg,
    paddingBottom: spacing.md,
  },
  backBtn: {
    width: 40,
    height: 40,
    borderRadius: 20,
    justifyContent: "center",
    alignItems: "center",
  },
  eyebrow: { fontSize: 10, fontWeight: "800", letterSpacing: 2 },
  title: { fontSize: 20, fontWeight: "700", letterSpacing: -0.4 },

  priceCard: {
    borderWidth: StyleSheet.hairlineWidth,
    borderRadius: radius.lg,
    padding: spacing.xl,
    marginTop: spacing.md,
  },
  priceLbl: { fontSize: 10, fontWeight: "800", letterSpacing: 2 },
  priceBig: {
    fontSize: 48,
    fontWeight: "700",
    letterSpacing: -1.6,
    marginTop: spacing.sm,
  },
  priceRange: { fontSize: 13, marginTop: 4 },
  multRow: {
    flexDirection: "row",
    marginTop: spacing.xl,
    gap: spacing.md,
  },
  multCell: { flex: 1 },
  multLbl: { fontSize: 9, fontWeight: "800", letterSpacing: 1.2, marginBottom: 2 },
  multVal: { fontSize: 14, fontWeight: "700" },

  groupLbl: {
    fontSize: 10,
    fontWeight: "800",
    letterSpacing: 2,
    marginBottom: spacing.md,
  },

  segWrap: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  segBtn: {
    paddingHorizontal: 14,
    height: 36,
    justifyContent: "center",
    borderRadius: 999,
    borderWidth: 1,
  },

  footer: {
    position: "absolute",
    left: 0,
    right: 0,
    bottom: 0,
    overflow: "hidden",
    borderTopWidth: StyleSheet.hairlineWidth,
    borderTopColor: "rgba(255,255,255,0.06)",
  },
  footerInner: {
    flexDirection: "row",
    alignItems: "center",
    paddingHorizontal: spacing.lg,
    paddingTop: 14,
    gap: spacing.md,
  },
  footLbl: { fontSize: 10, fontWeight: "800", letterSpacing: 2 },
  footVal: { fontSize: 22, fontWeight: "700", letterSpacing: -0.5, marginTop: 2 },
  finalize: {
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
    paddingHorizontal: 20,
    paddingVertical: 14,
    borderRadius: 999,
  },
  finalizeTxt: { fontSize: 14, fontWeight: "800", letterSpacing: 0.3 },
});
