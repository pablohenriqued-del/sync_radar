import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  ActivityIndicator,
  Share,
  Platform,
  TextInput,
} from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { useQuery } from "@tanstack/react-query";
import { useLocalSearchParams, useRouter } from "expo-router";
import { useState } from "react";
import { Image } from "expo-image";
import * as Clipboard from "expo-clipboard";
import * as Haptics from "expo-haptics";
import {
  ChevronLeft,
  ThumbsUp,
  ThumbsDown,
  Copy,
  Check,
  Share2,
  Play,
  MessageCircle,
  Trophy,
  Radio,
} from "lucide-react-native";

import { api, DealRoom, DealRoomTrack, Track } from "@/src/api";
import { useTheme, spacing, radius } from "@/src/theme";
import { StatusPill } from "@/src/components/StatusPill";

const BASE_URL = process.env.EXPO_PUBLIC_BACKEND_URL as string;

function formatBRL(n: number) {
  if (n >= 1_000_000) return `$${(n / 1_000_000).toFixed(2)}M`;
  if (n >= 1_000) return `$${(n / 1_000).toFixed(0)}K`;
  return `$${n}`;
}

export default function DealRoomScreen() {
  const { code, mode } = useLocalSearchParams<{ code: string; mode?: string }>();
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  const router = useRouter();
  const [copied, setCopied] = useState(false);
  const [openComment, setOpenComment] = useState<string | null>(null);
  const [commentText, setCommentText] = useState("");
  const [guestName, setGuestName] = useState("Guest");

  const isGuest = mode === "guest";

  const room = useQuery({
    queryKey: ["deal-room", code],
    queryFn: () => api.dealRoom(code!),
  });
  const analytics = useQuery({
    queryKey: ["deal-room-analytics", code],
    queryFn: () => api.dealRoomAnalytics(code!),
    refetchInterval: 6000,
  });

  async function copyLink() {
    const link = `${BASE_URL}/room/${code}?mode=guest`;
    await Clipboard.setStringAsync(link);
    if (Platform.OS !== "web") Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  }

  async function shareLink() {
    const link = `${BASE_URL}/room/${code}?mode=guest`;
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
      analytics.refetch();
    } catch {}
  }

  async function play(track_id: string) {
    if (Platform.OS !== "web") Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Medium);
    try {
      await api.playDealRoom(code!, track_id);
      room.refetch();
      analytics.refetch();
    } catch {}
  }

  async function sendComment(track_id: string) {
    const t = commentText.trim();
    if (!t) return;
    try {
      await api.commentDealRoom(code!, track_id, t, guestName || "Guest");
      setCommentText("");
      setOpenComment(null);
      room.refetch();
      analytics.refetch();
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
  const a = analytics.data;
  const quoteFor = (tid: string): DealRoomTrack | undefined =>
    r.quotes.find((q) => q.track_id === tid);

  return (
    <View style={[styles.root, { backgroundColor: colors.surface }]} testID={`deal-room-${r.code}`}>
      <ScrollView
        contentContainerStyle={{ paddingTop: insets.top, paddingBottom: 140 }}
        showsVerticalScrollIndicator={false}
      >
        {/* Watermark strip */}
        <View style={[styles.watermarkStrip, { backgroundColor: colors.brandTertiary }]}>
          <Radio color={colors.brandPrimary} size={12} strokeWidth={2.2} />
          <Text style={[styles.watermarkTxt, { color: colors.onBrandTertiary }]}>
            PREVIEW · WATERMARKED · CODE {r.code}
          </Text>
        </View>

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
              {isGuest ? "GUEST · " : ""}DEAL ROOM · {r.code}
            </Text>
          </View>
        </View>

        <View style={{ paddingHorizontal: spacing.lg, marginTop: spacing.md }}>
          <Text style={[styles.eyebrow, { color: colors.brandPrimary }]}>
            {r.briefing.client.toUpperCase()}
          </Text>
          <Text style={[styles.title, { color: colors.onSurface }]}>{r.briefing.project}</Text>
          <Text style={[styles.brief, { color: colors.onSurfaceTertiary }]}>{r.briefing.brief}</Text>

          {/* Analytics summary */}
          {a && (a.total_plays > 0 || a.total_votes > 0 || a.total_comments > 0) && (
            <View
              style={[
                styles.analyticsCard,
                { backgroundColor: colors.surfaceSecondary, borderColor: colors.border },
              ]}
              testID="analytics-summary"
            >
              <View style={styles.analyticsHead}>
                <Trophy color={colors.brandPrimary} size={14} strokeWidth={2.2} />
                <Text style={[styles.analyticsHeadTxt, { color: colors.brandPrimary }]}>
                  LIVE ANALYTICS
                </Text>
              </View>
              {a.winner && (
                <View style={styles.winnerRow}>
                  <Image
                    source={{ uri: a.winner.artwork_url }}
                    style={styles.winnerArt}
                    contentFit="cover"
                  />
                  <View style={{ flex: 1 }}>
                    <Text style={[styles.winnerLbl, { color: colors.muted }]}>
                      WINNING TRACK
                    </Text>
                    <Text style={[styles.winnerTitle, { color: colors.onSurface }]} numberOfLines={1}>
                      {a.winner.title}
                    </Text>
                    <Text style={[styles.winnerArtist, { color: colors.muted }]} numberOfLines={1}>
                      {a.winner.artist} · score {a.winner.score}
                    </Text>
                  </View>
                </View>
              )}
              <View style={styles.miniStats}>
                <Stat label="Plays" value={a.total_plays} accent={colors.onSurface} />
                <Stat label="Votes" value={a.total_votes} accent={colors.brandPrimary} />
                <Stat label="Comments" value={a.total_comments} accent={colors.success} />
              </View>
            </View>
          )}

          <View style={styles.metaWrap}>
            <View style={styles.metaCell}>
              <Text style={[styles.metaLbl, { color: colors.muted }]}>BUDGET</Text>
              <Text style={[styles.metaVal, { color: colors.brandPrimary }]}>
                {formatBRL(r.briefing.budget_brl)}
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

          {!isGuest && (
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
                  {copied ? "Guest link copied" : "Copy guest link"}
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
          )}
        </View>

        {/* Shortlisted tracks */}
        <View style={{ paddingHorizontal: spacing.lg, marginTop: spacing.xxl }}>
          <Text style={[styles.sectionEyebrow, { color: colors.brandPrimary }]}>SHORTLIST</Text>
          <Text style={[styles.sectionTitle, { color: colors.onSurface }]}>
            {r.tracks.length} tracks {isGuest ? "· pick your favorites" : "· agency vote"}
          </Text>
          <Text style={[styles.sectionSub, { color: colors.muted }]}>
            {isGuest
              ? "Preview each track and let the team know which ones you love."
              : "Tap 👍 to shortlist or 👎 to pass — votes update live."}
          </Text>
        </View>

        <View style={{ paddingHorizontal: spacing.lg, marginTop: spacing.lg, gap: spacing.md }}>
          {r.tracks.map((t: Track) => {
            const q = quoteFor(t.id);
            const open = openComment === t.id;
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
                  <TouchableOpacity
                    testID={`play-${t.id}`}
                    onPress={() => play(t.id)}
                    activeOpacity={0.85}
                    style={styles.playWrap}
                  >
                    <Image source={{ uri: t.artwork_url }} style={styles.art} contentFit="cover" />
                    <View style={[styles.playOverlay, { backgroundColor: "rgba(0,0,0,0.55)" }]}>
                      <Play color="#FFFFFF" size={20} strokeWidth={2.2} fill="#FFFFFF" />
                    </View>
                    {q && q.plays > 0 && (
                      <View style={[styles.playBadge, { backgroundColor: colors.brandPrimary }]}>
                        <Text style={styles.playBadgeTxt}>{q.plays}</Text>
                      </View>
                    )}
                  </TouchableOpacity>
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
                        {formatBRL(q.quote_mid)}
                      </Text>
                      <Text style={[styles.quoteRange, { color: colors.muted }]}>
                        {formatBRL(q.quote_low)} – {formatBRL(q.quote_high)}
                      </Text>
                    </View>
                    <View style={styles.voteRow}>
                      <TouchableOpacity
                        testID={`comment-${t.id}`}
                        onPress={() => {
                          setOpenComment(open ? null : t.id);
                          setCommentText("");
                        }}
                        activeOpacity={0.8}
                        style={[
                          styles.voteBtn,
                          { backgroundColor: colors.surfaceTertiary, borderColor: colors.border },
                        ]}
                      >
                        <MessageCircle color={colors.muted} size={16} strokeWidth={2} />
                        <Text style={[styles.voteCount, { color: colors.muted }]}>
                          {q.comments.length}
                        </Text>
                      </TouchableOpacity>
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
                          { backgroundColor: colors.brandTertiary, borderColor: "transparent" },
                        ]}
                      >
                        <ThumbsUp color={colors.brandPrimary} size={16} strokeWidth={2.2} />
                        <Text style={[styles.voteCount, { color: colors.brandPrimary }]}>{q.votes_up}</Text>
                      </TouchableOpacity>
                    </View>
                  </View>
                )}

                {open && (
                  <View style={styles.commentBox}>
                    <TextInput
                      testID={`comment-input-${t.id}`}
                      value={commentText}
                      onChangeText={setCommentText}
                      placeholder="Add a note for the team…"
                      placeholderTextColor={colors.muted}
                      multiline
                      style={[
                        styles.commentInput,
                        { color: colors.onSurface, backgroundColor: colors.surface, borderColor: colors.border },
                      ]}
                    />
                    <TouchableOpacity
                      testID={`comment-send-${t.id}`}
                      onPress={() => sendComment(t.id)}
                      activeOpacity={0.85}
                      style={[styles.commentSend, { backgroundColor: colors.brandPrimary }]}
                    >
                      <Text style={{ color: colors.onBrandPrimary, fontWeight: "800", fontSize: 12 }}>
                        Send
                      </Text>
                    </TouchableOpacity>
                  </View>
                )}

                {q && q.comments.length > 0 && (
                  <View style={styles.commentsList}>
                    {q.comments.slice(-3).map((c, i) => (
                      <View
                        key={i}
                        style={[styles.commentRow, { borderTopColor: colors.border }]}
                      >
                        <Text style={[styles.commentAuthor, { color: colors.brandPrimary }]}>
                          {c.author}
                        </Text>
                        <Text style={[styles.commentTxt, { color: colors.onSurfaceTertiary }]}>
                          {c.text}
                        </Text>
                      </View>
                    ))}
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

function Stat({
  label,
  value,
  accent,
}: {
  label: string;
  value: number;
  accent: string;
}) {
  const { colors } = useTheme();
  return (
    <View style={{ flex: 1 }}>
      <Text style={[styles.miniStatLbl, { color: colors.muted }]}>{label.toUpperCase()}</Text>
      <Text style={[styles.miniStatVal, { color: accent }]}>{value}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1 },
  center: { flex: 1, justifyContent: "center", alignItems: "center" },
  watermarkStrip: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 6,
    paddingVertical: 6,
  },
  watermarkTxt: { fontSize: 10, fontWeight: "800", letterSpacing: 1.6 },
  header: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    paddingHorizontal: spacing.lg,
    paddingTop: spacing.md,
  },
  backBtn: {
    width: 40,
    height: 40,
    borderRadius: 20,
    justifyContent: "center",
    alignItems: "center",
  },
  roomBadge: { paddingHorizontal: 12, paddingVertical: 6, borderRadius: 999 },
  eyebrow: { fontSize: 10, fontWeight: "800", letterSpacing: 2, marginTop: spacing.md, marginBottom: 6 },
  title: { fontSize: 30, fontWeight: "700", letterSpacing: -0.8, lineHeight: 34 },
  brief: { fontSize: 14, lineHeight: 21, marginTop: spacing.md, fontStyle: "italic" },

  analyticsCard: {
    marginTop: spacing.xl,
    borderRadius: radius.lg,
    borderWidth: StyleSheet.hairlineWidth,
    padding: spacing.lg,
  },
  analyticsHead: { flexDirection: "row", alignItems: "center", gap: 6, marginBottom: spacing.md },
  analyticsHeadTxt: { fontSize: 10, fontWeight: "800", letterSpacing: 1.6 },
  winnerRow: { flexDirection: "row", gap: spacing.md, alignItems: "center", marginBottom: spacing.md },
  winnerArt: { width: 52, height: 52, borderRadius: 10 },
  winnerLbl: { fontSize: 9, fontWeight: "800", letterSpacing: 1.4 },
  winnerTitle: { fontSize: 15, fontWeight: "700", marginTop: 2 },
  winnerArtist: { fontSize: 12, marginTop: 2 },
  miniStats: { flexDirection: "row", gap: spacing.md, marginTop: spacing.sm },
  miniStatLbl: { fontSize: 9, fontWeight: "800", letterSpacing: 1.2, marginBottom: 2 },
  miniStatVal: { fontSize: 22, fontWeight: "700", letterSpacing: -0.4 },

  metaWrap: { flexDirection: "row", gap: spacing.md, marginTop: spacing.xl },
  metaCell: { flex: 1 },
  metaLbl: { fontSize: 9, fontWeight: "800", letterSpacing: 1.2, marginBottom: 2 },
  metaVal: { fontSize: 16, fontWeight: "700" },

  shareRow: { flexDirection: "row", gap: spacing.sm, marginTop: spacing.xl },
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
  playWrap: { width: 64, height: 64, borderRadius: 10, overflow: "hidden" },
  art: { width: 64, height: 64, borderRadius: 10 },
  playOverlay: {
    ...StyleSheet.absoluteFillObject,
    justifyContent: "center",
    alignItems: "center",
  },
  playBadge: {
    position: "absolute",
    top: -4,
    right: -4,
    minWidth: 20,
    height: 20,
    borderRadius: 10,
    paddingHorizontal: 5,
    justifyContent: "center",
    alignItems: "center",
  },
  playBadgeTxt: { color: "#FFF", fontSize: 10, fontWeight: "800" },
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
    gap: spacing.sm,
  },
  quoteLbl: { fontSize: 9, fontWeight: "800", letterSpacing: 1.4, marginBottom: 4 },
  quoteMid: { fontSize: 22, fontWeight: "700", letterSpacing: -0.5 },
  quoteRange: { fontSize: 11, marginTop: 2 },
  voteRow: { flexDirection: "row", gap: 6 },
  voteBtn: {
    flexDirection: "row",
    alignItems: "center",
    gap: 4,
    paddingHorizontal: 10,
    paddingVertical: 8,
    borderRadius: 999,
    borderWidth: 1,
  },
  voteCount: { fontSize: 12, fontWeight: "800" },

  commentBox: {
    marginTop: spacing.md,
    flexDirection: "row",
    gap: spacing.sm,
    alignItems: "flex-end",
  },
  commentInput: {
    flex: 1,
    minHeight: 40,
    borderRadius: radius.md,
    borderWidth: StyleSheet.hairlineWidth,
    padding: spacing.md,
    fontSize: 13,
  },
  commentSend: {
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderRadius: radius.pill,
  },

  commentsList: { marginTop: spacing.md },
  commentRow: {
    paddingTop: spacing.sm,
    marginTop: spacing.sm,
    borderTopWidth: StyleSheet.hairlineWidth,
  },
  commentAuthor: { fontSize: 10, fontWeight: "800", letterSpacing: 0.8, marginBottom: 2 },
  commentTxt: { fontSize: 12, lineHeight: 18 },
});
