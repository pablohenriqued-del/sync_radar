import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  ActivityIndicator,
  Platform,
  Alert,
  Linking,
} from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { useQuery, useQueryClient, useMutation } from "@tanstack/react-query";
import { useLocalSearchParams, useRouter } from "expo-router";
import { Image } from "expo-image";
import {
  ChevronLeft,
  Plus,
  CircleDollarSign,
  Mail,
  Trash2,
  Pencil,
  CalendarDays,
  FileText,
  Download,
  Presentation,
} from "lucide-react-native";
import * as Haptics from "expo-haptics";

import { api } from "@/src/api";
import { useTheme, spacing, radius } from "@/src/theme";
import { StatusPill } from "@/src/components/StatusPill";
import { resolveMediaUrl } from "@/src/utils/media";

const BACKEND = process.env.EXPO_PUBLIC_BACKEND_URL as string;

function fmtBRL(n: number) {
  if (n >= 1_000_000) return `R$ ${(n / 1_000_000).toFixed(2).replace(".", ",")}M`;
  if (n >= 1_000) return `R$ ${(n / 1_000).toFixed(0)}k`;
  return `R$ ${n.toLocaleString("pt-BR")}`;
}

export default function DealDetail() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  const router = useRouter();
  const qc = useQueryClient();

  const deal = useQuery({ queryKey: ["deal", id], queryFn: () => api.deal(id!) });

  const removeTrack = useMutation({
    mutationFn: (track_id: string) => api.removeTrackFromDeal(id!, track_id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["deal", id] });
      qc.invalidateQueries({ queryKey: ["deals"] });
    },
  });

  function confirmRemove(track_id: string, title: string) {
    if (Platform.OS === "web") {
      if (confirm(`Remover "${title}" do deal?`)) removeTrack.mutate(track_id);
      return;
    }
    Alert.alert("Remover faixa", `Tirar "${title}" deste deal?`, [
      { text: "Cancelar", style: "cancel" },
      { text: "Remover", style: "destructive", onPress: () => removeTrack.mutate(track_id) },
    ]);
  }

  if (deal.isLoading || !deal.data) {
    return (
      <View style={[styles.center, { backgroundColor: colors.surface }]}>
        <ActivityIndicator color={colors.brandPrimary} />
      </View>
    );
  }
  const d = deal.data;
  const isCustom = d.custom === true;
  const savedByTrack: Record<string, typeof d.saved_quotes> = {};
  (d.saved_quotes || []).forEach((q) => {
    savedByTrack[q.track_id] = [...(savedByTrack[q.track_id] || []), q];
  });

  return (
    <View style={[styles.root, { backgroundColor: colors.surface }]} testID={`deal-${d.id}`}>
      <ScrollView
        contentContainerStyle={{ paddingBottom: 150, paddingTop: insets.top }}
        showsVerticalScrollIndicator={false}
      >
        <View style={styles.header}>
          <TouchableOpacity
            onPress={() => router.back()}
            activeOpacity={0.85}
            style={[styles.backBtn, { backgroundColor: colors.surfaceSecondary }]}
          >
            <ChevronLeft color={colors.onSurface} size={22} strokeWidth={2} />
          </TouchableOpacity>
          <View style={{ flexDirection: "row", gap: 8 }}>
            {isCustom && (
              <TouchableOpacity
                testID="edit-deal-btn"
                onPress={() => router.push(`/edit-deal/${d.id}`)}
                activeOpacity={0.85}
                style={[styles.editBtn, { backgroundColor: colors.surfaceSecondary, borderColor: colors.border }]}
              >
                <Pencil color={colors.onSurface} size={14} strokeWidth={2.2} />
                <Text style={[styles.editTxt, { color: colors.onSurface }]}>Editar</Text>
              </TouchableOpacity>
            )}
            <StatusPill kind={d.status} />
          </View>
        </View>

        <View style={{ paddingHorizontal: spacing.lg, marginTop: spacing.md }}>
          <Text style={[styles.eyebrow, { color: colors.brandPrimary }]}>
            {d.client.toUpperCase()}
          </Text>
          <Text style={[styles.title, { color: colors.onSurface }]}>{d.project}</Text>
          {!!d.brief && (
            <Text style={[styles.brief, { color: colors.onSurfaceTertiary }]}>{d.brief}</Text>
          )}

          {!!d.deadline && (
            <View style={[styles.deadlineBadge, { backgroundColor: colors.brandTertiary, borderColor: colors.brandPrimary }]}>
              <CalendarDays color={colors.brandPrimary} size={14} strokeWidth={2.2} />
              <Text style={[styles.deadlineTxt, { color: colors.brandPrimary }]}>
                Entrega: {new Date(d.deadline + "T00:00:00").toLocaleDateString("pt-BR")}
              </Text>
            </View>
          )}

          <View style={styles.metaGrid}>
            <MetaChip label="Budget" value={fmtBRL(d.budget_brl)} accent={colors.brandPrimary} />
            <MetaChip label="Território" value={d.territory} />
            <MetaChip label="Mídia" value={d.media} />
            <MetaChip label="Prazo" value={`${d.duration_months} meses`} />
            <MetaChip label="Exclusividade" value={d.exclusivity} />
          </View>

          {!isCustom && (
            <Text style={[styles.hint, { color: colors.muted }]}>
              Este é um briefing modelo. Adicione uma faixa para transformá-lo num deal editável.
            </Text>
          )}
        </View>

        {/* Shortlist de faixas */}
        <View style={{ paddingHorizontal: spacing.lg, marginTop: spacing.xxl }}>
          <View style={styles.rowBetween}>
            <Text style={[styles.sectionTitle, { color: colors.onSurface }]}>
              Faixas do deal · {d.tracks?.length ?? 0}
            </Text>
            <TouchableOpacity
              testID="add-track-to-deal"
              onPress={() => router.push(`/(tabs)/search?dealId=${d.id}`)}
              activeOpacity={0.85}
              style={[
                styles.addTrackBtn,
                { backgroundColor: colors.surfaceSecondary, borderColor: colors.border },
              ]}
            >
              <Plus color={colors.brandPrimary} size={14} strokeWidth={2.4} />
              <Text style={[styles.addTrackTxt, { color: colors.brandPrimary }]}>
                Adicionar faixa
              </Text>
            </TouchableOpacity>
          </View>

          {(d.tracks?.length ?? 0) === 0 && (
            <Text style={[styles.empty, { color: colors.muted }]}>
              Nenhuma faixa ainda. Use o Vibe Search ou o Catálogo para adicionar.
            </Text>
          )}

          {d.tracks?.map((t, idx) => {
            const quotes = savedByTrack[t.id] || [];
            return (
              <View
                key={t.id}
                style={[
                  styles.trackCard,
                  { backgroundColor: colors.surfaceSecondary, borderColor: colors.border },
                ]}
              >
                <TouchableOpacity
                  onPress={() => router.push(`/track/${t.id}`)}
                  activeOpacity={0.85}
                  style={styles.trackHead}
                >
                  <Text style={[styles.trackRank, { color: colors.muted }]}>
                    #{String(idx + 1).padStart(2, "0")}
                  </Text>
                  <Image source={{ uri: resolveMediaUrl(t.artwork_url) }} style={styles.art} contentFit="cover" />
                  <View style={{ flex: 1 }}>
                    <Text style={[styles.trackTitle, { color: colors.onSurface }]} numberOfLines={1}>
                      {t.title}
                    </Text>
                    <Text style={[styles.trackArtist, { color: colors.muted }]} numberOfLines={1}>
                      {t.artist} · {t.label ?? "Sony Music"}
                    </Text>
                  </View>
                </TouchableOpacity>

                {quotes.length > 0 && (
                  <View style={[styles.quoteList, { borderTopColor: colors.border }]}>
                    {quotes.map((q) => (
                      <View
                        key={q.id}
                        style={[
                          styles.quoteRow,
                          { backgroundColor: colors.surfaceTertiary, borderColor: colors.border },
                        ]}
                      >
                        <View style={{ flex: 1 }}>
                          <Text style={[styles.quoteLbl, { color: colors.muted }]}>
                            {q.option_label.toUpperCase()}
                          </Text>
                          <Text style={[styles.quoteVal, { color: colors.onSurface }]}>
                            {fmtBRL(q.mid_brl)}
                          </Text>
                          <Text style={[styles.quoteMeta, { color: colors.onSurfaceTertiary }]}>
                            {q.territory} · {q.media} · {q.duration_months}m · {q.exclusivity}
                          </Text>
                        </View>
                      </View>
                    ))}
                  </View>
                )}

                {/* Action row */}
                <View style={[styles.actionRow, { borderTopColor: colors.border }]}>
                  <TouchableOpacity
                    testID={`calc-${t.id}`}
                    onPress={() => router.push(`/calculator/${t.id}?dealId=${d.id}`)}
                    activeOpacity={0.85}
                    style={[styles.actBtn, { backgroundColor: colors.brandPrimary }]}
                  >
                    <CircleDollarSign color={colors.onBrandPrimary} size={15} strokeWidth={2.2} />
                    <Text style={[styles.actTxt, { color: colors.onBrandPrimary }]}>
                      License Quote
                    </Text>
                  </TouchableOpacity>
                  <TouchableOpacity
                    testID={`pitch-${t.id}`}
                    onPress={() => router.push(`/pitch/${t.id}?dealId=${d.id}`)}
                    activeOpacity={0.85}
                    style={[
                      styles.actBtn,
                      { backgroundColor: colors.surfaceTertiary, borderColor: colors.border, borderWidth: 1 },
                    ]}
                  >
                    <Mail color={colors.onSurface} size={15} strokeWidth={2} />
                    <Text style={[styles.actTxt, { color: colors.onSurface }]}>Pitch</Text>
                  </TouchableOpacity>
                  {isCustom && (
                    <TouchableOpacity
                      testID={`remove-${t.id}`}
                      onPress={() => confirmRemove(t.id, t.title)}
                      activeOpacity={0.85}
                      style={[styles.removeBtn, { backgroundColor: colors.surfaceTertiary }]}
                    >
                      <Trash2 color={colors.muted} size={14} strokeWidth={2} />
                    </TouchableOpacity>
                  )}
                </View>
              </View>
            );
          })}
        </View>

        {/* Documentos gerados — sempre visíveis se existem */}
        {(d.generated_docs?.length ?? 0) > 0 && (
          <View style={{ paddingHorizontal: spacing.lg, marginTop: spacing.xxl }}>
            <Text style={[styles.sectionTitle, { color: colors.onSurface }]}>
              Documentos gerados
            </Text>
            <Text style={[styles.hint, { color: colors.muted, marginTop: 4 }]}>
              Baixe ou reenvie as versões salvas. Gere novas versões a qualquer momento no Pitch.
            </Text>

            {d.generated_docs!.map((pkg) => (
              <View
                key={pkg.id}
                style={[
                  styles.docsCard,
                  { backgroundColor: colors.surfaceSecondary, borderColor: colors.border },
                ]}
              >
                <Text style={[styles.docsHdr, { color: colors.onSurface }]} numberOfLines={1}>
                  {pkg.track_title}
                </Text>
                <Text style={[styles.docsSub, { color: colors.muted }]} numberOfLines={1}>
                  {pkg.track_artist} · gerado em {new Date(pkg.generated_at).toLocaleString("pt-BR")}
                </Text>
                {pkg.documents.map((doc) => {
                  const url = doc.download_url.startsWith("http")
                    ? doc.download_url
                    : `${BACKEND}${doc.download_url}`;
                  const isPptx = doc.kind === "pitch_deck";
                  return (
                    <TouchableOpacity
                      key={doc.title + url}
                      onPress={async () => {
                        if (Platform.OS === "web") window.open(url, "_blank");
                        else await Linking.openURL(url);
                      }}
                      activeOpacity={0.85}
                      style={[styles.docsRow, { borderTopColor: colors.border }]}
                    >
                      {isPptx ? (
                        <Presentation color={colors.brandPrimary} size={16} strokeWidth={2.2} />
                      ) : (
                        <FileText color={colors.onSurfaceTertiary} size={16} strokeWidth={2.2} />
                      )}
                      <Text style={[styles.docsTitle, { color: colors.onSurface }]} numberOfLines={1}>
                        {doc.title}
                      </Text>
                      <Download color={colors.brandPrimary} size={14} strokeWidth={2.2} />
                    </TouchableOpacity>
                  );
                })}
              </View>
            ))}
          </View>
        )}
      </ScrollView>
    </View>
  );
}

function MetaChip({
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
    <View style={[styles.metaChip, { backgroundColor: colors.surfaceSecondary, borderColor: colors.border }]}>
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
    justifyContent: "space-between",
    alignItems: "center",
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
  eyebrow: { fontSize: 10, fontWeight: "800", letterSpacing: 2, marginBottom: 6 },
  title: { fontSize: 28, fontWeight: "700", letterSpacing: -0.8, lineHeight: 32 },
  brief: { fontSize: 14, lineHeight: 20, marginTop: spacing.md, fontStyle: "italic" },

  metaGrid: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 8,
    marginTop: spacing.lg,
  },
  metaChip: {
    paddingHorizontal: 12,
    paddingVertical: 10,
    borderRadius: radius.md,
    borderWidth: StyleSheet.hairlineWidth,
    minWidth: "30%",
  },
  metaLbl: { fontSize: 9, fontWeight: "800", letterSpacing: 1.2, marginBottom: 2 },
  metaVal: { fontSize: 13, fontWeight: "700" },
  hint: { fontSize: 12, marginTop: spacing.md, fontStyle: "italic" },

  rowBetween: { flexDirection: "row", alignItems: "center", justifyContent: "space-between" },
  sectionTitle: { fontSize: 18, fontWeight: "700", letterSpacing: -0.3 },
  addTrackBtn: {
    flexDirection: "row",
    alignItems: "center",
    gap: 4,
    paddingHorizontal: 10,
    paddingVertical: 8,
    borderRadius: 999,
    borderWidth: StyleSheet.hairlineWidth,
  },
  addTrackTxt: { fontSize: 11, fontWeight: "800", letterSpacing: 0.3 },
  empty: { fontSize: 12, marginTop: spacing.md, fontStyle: "italic" },

  trackCard: {
    borderWidth: StyleSheet.hairlineWidth,
    borderRadius: radius.lg,
    marginTop: spacing.md,
    overflow: "hidden",
  },
  trackHead: {
    flexDirection: "row",
    alignItems: "center",
    padding: spacing.md,
    gap: spacing.md,
  },
  trackRank: { fontSize: 11, fontWeight: "800", letterSpacing: 1, width: 24 },
  art: { width: 48, height: 48, borderRadius: 8 },
  trackTitle: { fontSize: 15, fontWeight: "700", letterSpacing: -0.2 },
  trackArtist: { fontSize: 12, marginTop: 2 },

  quoteList: {
    borderTopWidth: StyleSheet.hairlineWidth,
    padding: spacing.md,
    gap: 8,
  },
  quoteRow: {
    padding: 12,
    borderRadius: radius.md,
    borderWidth: StyleSheet.hairlineWidth,
  },
  quoteLbl: { fontSize: 9, fontWeight: "800", letterSpacing: 1.2 },
  quoteVal: { fontSize: 19, fontWeight: "700", letterSpacing: -0.4, marginTop: 2 },
  quoteMeta: { fontSize: 11, marginTop: 2 },

  actionRow: {
    flexDirection: "row",
    padding: spacing.md,
    gap: 8,
    borderTopWidth: StyleSheet.hairlineWidth,
  },
  actBtn: {
    flex: 1,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 6,
    paddingVertical: 11,
    borderRadius: 999,
  },
  actTxt: { fontSize: 12, fontWeight: "800", letterSpacing: 0.3 },
  removeBtn: {
    width: 36,
    height: 36,
    borderRadius: 18,
    justifyContent: "center",
    alignItems: "center",
  },

  roomBtn: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 8,
    paddingVertical: 14,
    borderRadius: 999,
    borderWidth: 1,
  },
  roomTxt: { fontSize: 13, fontWeight: "800", letterSpacing: 0.3 },

  editBtn: {
    flexDirection: "row",
    alignItems: "center",
    gap: 5,
    paddingHorizontal: 12,
    paddingVertical: 7,
    borderRadius: 999,
    borderWidth: StyleSheet.hairlineWidth,
  },
  editTxt: { fontSize: 11, fontWeight: "800", letterSpacing: 0.3 },

  deadlineBadge: {
    alignSelf: "flex-start",
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    paddingHorizontal: 10,
    paddingVertical: 6,
    borderRadius: 999,
    borderWidth: 1,
    marginTop: spacing.md,
  },
  deadlineTxt: { fontSize: 11, fontWeight: "800", letterSpacing: 0.3 },

  docsCard: {
    marginTop: spacing.md,
    borderRadius: radius.lg,
    borderWidth: StyleSheet.hairlineWidth,
    padding: spacing.md,
  },
  docsHdr: { fontSize: 15, fontWeight: "800", letterSpacing: -0.2 },
  docsSub: { fontSize: 11, marginTop: 2 },
  docsRow: {
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
    paddingVertical: 12,
    marginTop: 8,
    borderTopWidth: StyleSheet.hairlineWidth,
  },
  docsTitle: { flex: 1, fontSize: 13, fontWeight: "700" },
});
