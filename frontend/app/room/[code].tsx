import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  ActivityIndicator,
  Share,
  Platform,
} from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { useQuery } from "@tanstack/react-query";
import { useLocalSearchParams, useRouter } from "expo-router";
import { useState } from "react";
import { Image } from "expo-image";
import * as Clipboard from "expo-clipboard";
import * as Haptics from "expo-haptics";
import { ChevronLeft, ThumbsUp, ThumbsDown, Copy, Check, Share2 } from "lucide-react-native";

import { api, DealRoom, DealRoomTrack, Track } from "@/src/api";
import { useTheme, spacing, radius } from "@/src/theme";
import { StatusPill } from "@/src/components/StatusPill";

const BASE_URL = process.env.EXPO_PUBLIC_BACKEND_URL as string;

function formatUSD(n: number) {
  if (n >= 1_000_000) return `$${(n / 1_000_000).toFixed(2)}M`;
  if (n >= 1_000) return `$${(n / 1_000).toFixed(0)}K`;
  return `$${n}`;
}

export default function DealRoomScreen() {
  const { code } = useLocalSearchParams<{ code: string }>();
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  const router = useRouter();
  const [copied, setCopied] = useState(false);

  const room = useQuery({
    queryKey: ["deal-room", code],
    queryFn: () => api.dealRoom(code!),
  });

  async function copyLink() {
    const link = `${BASE_URL}/room/${code}`;
    await Clipboard.setStringAsync(link);
    if (Platform.OS !== "web") Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  }

  async function shareLink() {
    const link = `${BASE_URL}/room/${code}`;
    try {
      await Share.share({
        title: "Sony Music · Deal Room",
        message: `Sync Radar Deal Room ${code}\n${link}`,
      });
    } catch {}
  }

  async function vote(track_id: string, v: "up" | "down") {
    if (Platform.OS !== "web") Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
    try {
      await api.voteDealRoom(code!, track_id, v);
      room.refetch();
    } catch {}
  }

  if (room.isLoading || !room.data) {
    return (
      <View style={[styles.center, { backgroundColor: colors.surface }]}>
        <ActivityIndicator color={colors.brandPrimary} />
      </View>
    );
  }
  const r: DealRoom = room.data;
  const quoteFor = (tid: string): DealRoomTrack | undefined => r.quotes.find((q) => q.track_id === tid);

  return (
    <View style={[styles.root, { backgroundColor: colors.surface }]} testID={`deal-room-${r.code}`}>
      <ScrollView
        contentContainerStyle={{ paddingTop: insets.top, paddingBottom: 140 }}
        showsVerticalScrollIndicator={false}
      >
        <View style={styles.header}>
          <TouchableOpacity
            testID="room-back"
            onPress={() => (router.canGoBack() ? router.back() : router.replace("/(tabs)"))}
            activeOpacity={0.85}
            style={[styles.backBtn, { backgroundColor: colors.surfaceSecondary }]}
          >
            <ChevronLeft color={colors.onSurface} size={22} strokeWidth={2} />
          </TouchableOpacity>
          <View style={[styles.roomBadge, { backgroundColor: colors.brandTertiary }]}>
            <Text style={{ color: colors.onBrandTertiary, fontSize: 10, fontWeight: "800", letterSpacing: 1.5 }}>
              DEAL ROOM · {r.code}
            </Text>
          </View>
        </View>

        <View style={{ paddingHorizontal: spacing.lg, marginTop: spacing.md }}>
          <Text style={[styles.eyebrow, { color: colors.brandPrimary }]}>
            {r.briefing.client.toUpperCase()}
          </Text>
          <Text style={[styles.title, { color: colors.onSurface }]}>{r.briefing.project}</Text>
          <Text style={[styles.brief, { color: colors.onSurfaceTertiary }]}>{r.briefing.brief}</Text>

          <View style={styles.metaWrap}>
            <View style={styles.metaCell}>
              <Text style={[styles.metaLbl, { color: colors.muted }]}>BUDGET</Text>
              <Text style={[styles.metaVal, { color: colors.brandPrimary }]}>
                {formatUSD(r.briefing.budget_usd)}
              </Text>
            </View>
            <View style={styles.metaCell}>
              <Text style={[styles.metaLbl, { color: colors.muted }]}>MEDIA</Text>
              <Text style={[styles.metaVal, { color: colors.onSurface }]} numberOfLines={1}>
                {r.briefing.media}
              </Text>
            </View>
            <View style={styles.metaCell}>
              <Text style={[styles.metaLbl, { color: colors.muted }]}>TERM</Text>
              <Text style={[styles.metaVal, { color: colors.onSurface }]}>
                {r.briefing.duration_months}mo
              </Text>
            </View>
          </View>

          {/* Share actions */}
          <View style={styles.shareRow}>
            <TouchableOpacity
              testID="room-copy"
              onPress={copyLink}
              activeOpacity={0.85}
              style={[styles.shareBtn, { backgroundColor: colors.surfaceSecondary, borderColor: colors.border }]}
            >
              {copied ? (
                <Check color={colors.success} size={16} strokeWidth={2.2} />
              ) : (
                <Copy color={colors.onSurface} size={16} strokeWidth={2} />
              )}
              <Text style={[styles.shareTxt, { color: copied ? colors.success : colors.onSurface }]}>
                {copied ? "Copied link" : "Copy link"}
              </Text>
            </TouchableOpacity>
            <TouchableOpacity
              testID="room-share"
              onPress={shareLink}
              activeOpacity={0.85}
              style={[styles.shareBtn, { backgroundColor: colors.brandPrimary, borderColor: colors.brandPrimary }]}
            >
              <Share2 color={colors.onBrandPrimary} size={16} strokeWidth={2.2} />
              <Text style={[styles.shareTxt, { color: colors.onBrandPrimary }]}>Share</Text>
            </TouchableOpacity>
          </View>
        </View>

        {/* Shortlisted tracks */}
        <View style={{ paddingHorizontal: spacing.lg, marginTop: spacing.xxl }}>
          <Text style={[styles.sectionEyebrow, { color: colors.brandPrimary }]}>SHORTLIST</Text>
          <Text style={[styles.sectionTitle, { color: colors.onSurface }]}>
            {r.tracks.length} tracks · agency vote
          </Text>
          <Text style={[styles.sectionSub, { color: colors.muted }]}>
            Tap 👍 to shortlist or 👎 to pass — the team sees votes live.
          </Text>
        </View>

        <View style={{ paddingHorizontal: spacing.lg, marginTop: spacing.lg, gap: spacing.md }}>
          {r.tracks.map((t: Track) => {
            const q = quoteFor(t.id);
            return (
              <View
                key={t.id}
                testID={`room-track-${t.id}`}
                style={[
                  styles.card,
                  { backgroundColor: colors.surfaceSecondary, borderColor: colors.border },
                ]}
              >
                <View style={styles.cardTop}>
                  <Image source={{ uri: t.artwork_url }} style={styles.art} contentFit="cover" />
                  <View style={{ flex: 1 }}>
                    <View style={styles.titleRow}>
                      <Text style={[styles.trackTitle, { color: colors.onSurface }]} numberOfLines={1}>
                        {t.title}
                      </Text>
                      <StatusPill kind={t.clearance_status} />
                    </View>
                    <Text style={[styles.artist, { color: colors.muted }]} numberOfLines={1}>
                      {t.artist} · {t.genre} · {t.year}
                    </Text>
                    <View style={styles.moodRow}>
                      {t.mood.slice(0, 3).map((m) => (
                        <View key={m} style={[styles.moodChip, { backgroundColor: colors.brandTertiary }]}>
                          <Text style={[styles.moodTxt, { color: colors.onBrandTertiary }]}>{m}</Text>
                        </View>
                      ))}
                    </View>
                  </View>
                </View>

                {q && (
                  <View style={[styles.quoteRow, { borderTopColor: colors.border }]}>
                    <View style={{ flex: 1 }}>
                      <Text style={[styles.quoteLbl, { color: colors.muted }]}>QUOTE</Text>
                      <Text style={[styles.quoteMid, { color: colors.onSurface }]}>
                        {formatUSD(q.quote_mid)}
                      </Text>
                      <Text style={[styles.quoteRange, { color: colors.muted }]}>
                        {formatUSD(q.quote_low)} – {formatUSD(q.quote_high)}
                      </Text>
                    </View>
                    <View style={styles.voteRow}>
                      <TouchableOpacity
                        testID={`vote-down-${t.id}`}
                        onPress={() => vote(t.id, "down")}
                        activeOpacity={0.8}
                        style={[
                          styles.voteBtn,
                          { backgroundColor: colors.surfaceTertiary, borderColor: colors.border },
                        ]}
                      >
                        <ThumbsDown color={colors.muted} size={16} strokeWidth={2} />
                        <Text style={[styles.voteCount, { color: colors.muted }]}>{q.votes_down}</Text>
                      </TouchableOpacity>
                      <TouchableOpacity
                        testID={`vote-up-${t.id}`}
                        onPress={() => vote(t.id, "up")}
                        activeOpacity={0.8}
                        style={[
                          styles.voteBtn,
                          styles.voteUp,
                          { backgroundColor: colors.brandTertiary, borderColor: "transparent" },
                        ]}
                      >
                        <ThumbsUp color={colors.brandPrimary} size={16} strokeWidth={2.2} />
                        <Text style={[styles.voteCount, { color: colors.brandPrimary }]}>{q.votes_up}</Text>
                      </TouchableOpacity>
                    </View>
                  </View>
                )}
              </View>
            );
          })}
        </View>
      </ScrollView>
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
  roomBadge: {
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 999,
  },
  eyebrow: { fontSize: 10, fontWeight: "800", letterSpacing: 2, marginTop: spacing.md, marginBottom: 6 },
  title: { fontSize: 30, fontWeight: "700", letterSpacing: -0.8, lineHeight: 34 },
  brief: { fontSize: 14, lineHeight: 21, marginTop: spacing.md, fontStyle: "italic" },
  metaWrap: {
    flexDirection: "row",
    gap: spacing.md,
    marginTop: spacing.xl,
  },
  metaCell: { flex: 1 },
  metaLbl: { fontSize: 9, fontWeight: "800", letterSpacing: 1.2, marginBottom: 2 },
  metaVal: { fontSize: 16, fontWeight: "700" },

  shareRow: {
    flexDirection: "row",
    gap: spacing.sm,
    marginTop: spacing.xl,
  },
  shareBtn: {
    flex: 1,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 6,
    paddingVertical: 12,
    borderRadius: radius.pill,
    borderWidth: 1,
  },
  shareTxt: { fontSize: 13, fontWeight: "700" },

  sectionEyebrow: { fontSize: 10, fontWeight: "800", letterSpacing: 2, marginBottom: 4 },
  sectionTitle: { fontSize: 22, fontWeight: "700", letterSpacing: -0.4 },
  sectionSub: { fontSize: 12, marginTop: 4, lineHeight: 18 },

  card: {
    borderRadius: radius.lg,
    borderWidth: StyleSheet.hairlineWidth,
    padding: spacing.lg,
  },
  cardTop: { flexDirection: "row", gap: spacing.md },
  art: { width: 64, height: 64, borderRadius: 10 },
  titleRow: { flexDirection: "row", alignItems: "center", gap: 8 },
  trackTitle: { fontSize: 16, fontWeight: "700", letterSpacing: -0.3, flexShrink: 1 },
  artist: { fontSize: 12, marginTop: 2 },
  moodRow: { flexDirection: "row", flexWrap: "wrap", gap: 5, marginTop: 8 },
  moodChip: { paddingHorizontal: 8, paddingVertical: 3, borderRadius: 999 },
  moodTxt: { fontSize: 10, fontWeight: "600" },

  quoteRow: {
    flexDirection: "row",
    alignItems: "flex-end",
    marginTop: spacing.lg,
    paddingTop: spacing.md,
    borderTopWidth: StyleSheet.hairlineWidth,
    gap: spacing.md,
  },
  quoteLbl: { fontSize: 9, fontWeight: "800", letterSpacing: 1.4, marginBottom: 4 },
  quoteMid: { fontSize: 22, fontWeight: "700", letterSpacing: -0.5 },
  quoteRange: { fontSize: 11, marginTop: 2 },
  voteRow: { flexDirection: "row", gap: 8 },
  voteBtn: {
    flexDirection: "row",
    alignItems: "center",
    gap: 4,
    paddingHorizontal: 12,
    paddingVertical: 8,
    borderRadius: 999,
    borderWidth: 1,
  },
  voteUp: {},
  voteCount: { fontSize: 12, fontWeight: "800" },
});
