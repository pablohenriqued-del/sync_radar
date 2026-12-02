import {
  View,
  Text,
  StyleSheet,
  TextInput,
  TouchableOpacity,
  ScrollView,
  ActivityIndicator,
  Keyboard,
  Platform,
} from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { useState } from "react";
import { useRouter, useLocalSearchParams } from "expo-router";
import { useQuery } from "@tanstack/react-query";
import { Image } from "expo-image";
import * as Haptics from "expo-haptics";
import { Sparkles, ArrowRight, Wand2, ChevronLeft } from "lucide-react-native";

import { api, VibeSearchResponse } from "@/src/api";
import { useTheme, spacing, radius } from "@/src/theme";
import { resolveMediaUrl } from "@/src/utils/media";

const PRESETS = [
  "Pôr do sol brasileiro, acústico, uplifting — comercial de banco 30s",
  "Sertanejo feminino emocional para novela das 21h",
  "Funk brasileiro premium, confiante, urbano — campanha de tênis",
  "Bossa nova moderna, elegante, verão carioca — moda praia",
];

export default function VibeSearch() {
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  const router = useRouter();
  const { dealId } = useLocalSearchParams<{ dealId?: string }>();

  const [brief, setBrief] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<VibeSearchResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function submit(text?: string) {
    const q = (text ?? brief).trim();
    if (!q) return;
    if (Platform.OS !== "web") Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Heavy);
    setBrief(q);
    setLoading(true);
    setError(null);
    setResult(null);
    Keyboard.dismiss();
    try {
      const r = await api.vibeSearch(q);
      setResult(r);
    } catch (e) {
      setError("A busca falhou. Tente novamente.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <View style={[styles.root, { backgroundColor: colors.surface }]} testID="vibe-search-screen">
      <ScrollView
        contentContainerStyle={{
          paddingTop: insets.top + spacing.lg,
          paddingBottom: 140,
          paddingHorizontal: spacing.lg,
        }}
        keyboardShouldPersistTaps="handled"
        showsVerticalScrollIndicator={false}
      >
        <View style={styles.headerRow}>
          {!!dealId && (
            <TouchableOpacity
              testID="search-back"
              onPress={() => (router.canGoBack() ? router.back() : router.replace(`/deal/${dealId}`))}
              activeOpacity={0.85}
              style={[styles.backBtn, { backgroundColor: colors.surfaceSecondary }]}
            >
              <ChevronLeft color={colors.onSurface} size={20} strokeWidth={2} />
            </TouchableOpacity>
          )}
          <View style={[styles.iconChip, { backgroundColor: colors.brandTertiary }]}>
            <Wand2 color={colors.brandPrimary} size={16} strokeWidth={2} />
          </View>
          <Text style={[styles.eyebrow, { color: colors.brandPrimary }]}>VIBE SEARCH · AI</Text>
        </View>

        {!!dealId && (
          <View style={[styles.dealBanner, { backgroundColor: colors.brandTertiary, borderColor: colors.brandPrimary }]}>
            <Text style={[styles.dealBannerTxt, { color: colors.brandPrimary }]}>
              Faixas selecionadas aqui serão adicionadas ao seu deal automaticamente.
            </Text>
          </View>
        )}

        <Text style={[styles.hero, { color: colors.onSurface }]}>
          Descreva a cena.{"\n"}
          <Text style={{ color: colors.muted }}>Nós encontramos o som.</Text>
        </Text>

        {/* Prompt input */}
        <View
          style={[
            styles.inputWrap,
            { backgroundColor: colors.surfaceSecondary, borderColor: colors.border },
          ]}
        >
          <TextInput
            testID="vibe-input"
            value={brief}
            onChangeText={setBrief}
            placeholder="Ex: nostálgico, anos 80, otimista, para comercial de carro, 30 segundos, crescendo no refrão"
            placeholderTextColor={colors.muted}
            multiline
            style={[styles.input, { color: colors.onSurface }]}
            editable={!loading}
          />
          <TouchableOpacity
            testID="vibe-submit"
            onPress={() => submit()}
            disabled={loading || brief.trim().length === 0}
            activeOpacity={0.85}
            style={[
              styles.submitBtn,
              {
                backgroundColor:
                  brief.trim().length === 0 ? colors.surfaceTertiary : colors.brandPrimary,
              },
            ]}
          >
            {loading ? (
              <ActivityIndicator color={colors.onBrandPrimary} />
            ) : (
              <>
                <Sparkles color={colors.onBrandPrimary} size={16} strokeWidth={2.2} />
                <Text style={[styles.submitTxt, { color: colors.onBrandPrimary }]}>
                  Buscar faixas
                </Text>
              </>
            )}
          </TouchableOpacity>
        </View>

        {/* Presets */}
        {!result && !loading && (
          <View style={{ marginTop: spacing.xxl }}>
            <Text style={[styles.presetsLabel, { color: colors.muted }]}>PROMPTS RÁPIDOS</Text>
            <View style={styles.presetsWrap}>
              {PRESETS.map((p, i) => (
                <TouchableOpacity
                  key={i}
                  testID={`preset-${i}`}
                  onPress={() => submit(p)}
                  activeOpacity={0.8}
                  style={[
                    styles.preset,
                    { backgroundColor: colors.surfaceSecondary, borderColor: colors.border },
                  ]}
                >
                  <Text style={[styles.presetTxt, { color: colors.onSurfaceSecondary }]}>{p}</Text>
                </TouchableOpacity>
              ))}
            </View>
          </View>
        )}

        {loading && (
          <View style={styles.loadingWrap}>
            <View style={[styles.pulseDot, { backgroundColor: colors.brandPrimary }]} />
            <Text style={[styles.loadingTxt, { color: colors.muted }]}>
              Analisando o catálogo Sony Music…
            </Text>
          </View>
        )}

        {error && (
          <View style={[styles.errorBox, { backgroundColor: "rgba(255,69,58,0.12)" }]}>
            <Text style={{ color: colors.error }}>{error}</Text>
          </View>
        )}

        {result && (
          <View style={{ marginTop: spacing.xxl }}>
            <Text style={[styles.summaryTxt, { color: colors.onSurfaceTertiary }]}>
              “{result.summary}”
            </Text>
            <Text style={[styles.resultsCount, { color: colors.muted }]}>
              {result.matches.length} matches · ordenados por acurácia
            </Text>
            <View style={{ gap: spacing.md, marginTop: spacing.lg }}>
              {result.matches.map((m, idx) => (
                <MatchCard key={m.track_id} match={m} rank={idx + 1} dealId={dealId} />
              ))}
            </View>

            <TouchableOpacity
              testID="new-search"
              onPress={() => {
                setResult(null);
                setBrief("");
              }}
              activeOpacity={0.8}
              style={[styles.newSearch, { borderColor: colors.border }]}
            >
              <Text style={{ color: colors.muted, fontWeight: "600" }}>Nova busca</Text>
            </TouchableOpacity>
          </View>
        )}
      </ScrollView>
    </View>
  );
}

function MatchCard({
  match,
  rank,
  dealId,
}: {
  match: { track_id: string; confidence: number; reasons: string[]; hook_moment_sec: number };
  rank: number;
  dealId?: string;
}) {
  const { colors } = useTheme();
  const router = useRouter();
  const trackQuery = useTrackLite(match.track_id);
  const pct = Math.min(98, Math.max(0, match.confidence));
  const barPct = pct; // scale 0-100 for visual honesty
  const [adding, setAdding] = useState(false);

  async function handlePress() {
    if (!dealId) {
      router.push(`/track/${match.track_id}`);
      return;
    }
    // Direct-add flow when user came from a deal
    try {
      setAdding(true);
      await api.addTrackToDeal(dealId, match.track_id);
      router.replace(`/deal/${dealId}`);
    } catch {
      router.push(`/track/${match.track_id}`);
    } finally {
      setAdding(false);
    }
  }

  return (
    <TouchableOpacity
      testID={`match-${match.track_id}`}
      onPress={handlePress}
      activeOpacity={0.85}
      disabled={adding}
      style={[
        styles.matchCard,
        { backgroundColor: colors.surfaceSecondary, borderColor: colors.border, opacity: adding ? 0.6 : 1 },
      ]}
    >
      <View style={styles.matchTop}>
        <Text style={[styles.rank, { color: colors.muted }]}>#{String(rank).padStart(2, "0")}</Text>
        <View style={[styles.confChip, { backgroundColor: colors.brandPrimary }]}>
          <Text style={{ color: "#FFFFFF", fontWeight: "800", fontSize: 11, letterSpacing: 0.3 }}>
            {pct}% ACURÁCIA
          </Text>
        </View>
        <View style={{ flex: 1 }} />
        <ArrowRight color={colors.muted} size={18} strokeWidth={1.8} />
      </View>

      {/* Accuracy progress bar */}
      <View
        style={[styles.accBar, { backgroundColor: colors.border }]}
        accessibilityLabel={`Acurácia ${pct} por cento`}
      >
        <View
          style={[
            styles.accBarFill,
            { width: `${barPct}%`, backgroundColor: colors.brandPrimary },
          ]}
        />
      </View>

      <View style={styles.matchBody}>
        {trackQuery && (
          <Image
            source={{ uri: resolveMediaUrl(trackQuery.artwork_url) }}
            style={styles.matchArt}
            contentFit="cover"
          />
        )}
        <View style={{ flex: 1 }}>
          <Text style={[styles.matchTitle, { color: colors.onSurface }]} numberOfLines={1}>
            {trackQuery?.title ?? match.track_id}
          </Text>
          <Text style={[styles.matchArtist, { color: colors.muted }]} numberOfLines={1}>
            {trackQuery ? `${trackQuery.artist} · ${trackQuery.year}` : ""}
          </Text>
          <Text style={[styles.matchDesc, { color: colors.onSurfaceTertiary }]} numberOfLines={2}>
            {trackQuery?.description}
          </Text>
        </View>
      </View>

      {match.reasons.length > 0 && (
        <View style={styles.reasonBlock}>
          <Text style={[styles.reasonLabel, { color: colors.brandPrimary }]}>
            POR QUE COMBINA
          </Text>
          <View style={styles.reasonsWrap}>
            {match.reasons.map((r, i) => (
              <View
                key={i}
                style={[styles.reasonChip, { backgroundColor: colors.brandTertiary }]}
              >
                <Text style={[styles.reasonTxt, { color: colors.onBrandTertiary }]}>{r}</Text>
              </View>
            ))}
          </View>
        </View>
      )}
    </TouchableOpacity>
  );
}

function useTrackLite(id: string) {
  const q = useQuery({ queryKey: ["track", id], queryFn: () => api.track(id) });
  return q.data;
}

const styles = StyleSheet.create({
  root: { flex: 1 },
  headerRow: { flexDirection: "row", alignItems: "center", gap: 8 },
  iconChip: {
    width: 30,
    height: 30,
    borderRadius: 8,
    justifyContent: "center",
    alignItems: "center",
  },
  eyebrow: { fontSize: 10, fontWeight: "800", letterSpacing: 2 },
  backBtn: {
    width: 36,
    height: 36,
    borderRadius: 18,
    justifyContent: "center",
    alignItems: "center",
  },
  dealBanner: {
    marginTop: spacing.md,
    padding: 12,
    borderRadius: 10,
    borderWidth: 1,
  },
  dealBannerTxt: { fontSize: 12, fontWeight: "700", letterSpacing: 0.3 },
  hero: {
    fontSize: 34,
    fontWeight: "700",
    lineHeight: 40,
    letterSpacing: -1,
    marginTop: spacing.lg,
    marginBottom: spacing.xl,
  },
  inputWrap: {
    borderWidth: StyleSheet.hairlineWidth,
    borderRadius: radius.lg,
    padding: spacing.lg,
  },
  input: {
    fontSize: 15,
    lineHeight: 22,
    minHeight: 88,
    textAlignVertical: "top",
  },
  submitBtn: {
    marginTop: spacing.md,
    flexDirection: "row",
    alignSelf: "flex-start",
    alignItems: "center",
    paddingHorizontal: spacing.lg,
    paddingVertical: 12,
    borderRadius: radius.pill,
    gap: 6,
  },
  submitTxt: { fontSize: 14, fontWeight: "700" },

  presetsLabel: {
    fontSize: 10,
    fontWeight: "800",
    letterSpacing: 2,
    marginBottom: spacing.md,
  },
  presetsWrap: { gap: spacing.sm },
  preset: {
    borderWidth: StyleSheet.hairlineWidth,
    borderRadius: radius.md,
    padding: spacing.md,
  },
  presetTxt: { fontSize: 13, lineHeight: 19 },

  loadingWrap: {
    marginTop: spacing.xxxl,
    alignItems: "center",
    gap: spacing.md,
  },
  pulseDot: {
    width: 14,
    height: 14,
    borderRadius: 7,
    shadowColor: "#D91627",
    shadowOpacity: 1,
    shadowRadius: 12,
  },
  loadingTxt: { fontSize: 13, letterSpacing: 0.4 },

  errorBox: {
    marginTop: spacing.xl,
    padding: spacing.md,
    borderRadius: radius.md,
  },

  summaryTxt: {
    fontSize: 15,
    lineHeight: 22,
    fontStyle: "italic",
  },
  resultsCount: {
    fontSize: 11,
    fontWeight: "700",
    letterSpacing: 1.2,
    marginTop: spacing.md,
    textTransform: "uppercase",
  },

  matchCard: {
    borderRadius: radius.lg,
    borderWidth: StyleSheet.hairlineWidth,
    padding: spacing.lg,
  },
  matchTop: {
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
    marginBottom: spacing.md,
  },
  rank: { fontSize: 11, fontWeight: "800", letterSpacing: 1 },
  confChip: {
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: 999,
  },
  matchBody: {
    flexDirection: "row",
    gap: spacing.md,
    marginBottom: spacing.md,
  },
  matchArt: {
    width: 64,
    height: 64,
    borderRadius: radius.md,
  },
  matchTitle: { fontSize: 16, fontWeight: "700", letterSpacing: -0.2 },
  matchArtist: { fontSize: 12, marginTop: 2 },
  matchDesc: { fontSize: 12, lineHeight: 17, marginTop: 6 },
  reasonChip: {
    paddingHorizontal: 10,
    paddingVertical: 6,
    borderRadius: 10,
    maxWidth: "100%",
    flexShrink: 1,
  },
  reasonTxt: { fontSize: 11, fontWeight: "600", flexShrink: 1 },
  reasonsWrap: { flexDirection: "row", flexWrap: "wrap", gap: 6 },
  reasonBlock: { marginTop: 14 },
  reasonLabel: {
    fontSize: 10,
    fontWeight: "900",
    letterSpacing: 1.6,
    marginBottom: 8,
  },
  accBar: {
    height: 6,
    borderRadius: 3,
    marginTop: 10,
    overflow: "hidden",
  },
  accBarFill: {
    height: 6,
    borderRadius: 3,
  },

  newSearch: {
    marginTop: spacing.xxl,
    alignSelf: "center",
    paddingHorizontal: spacing.lg,
    paddingVertical: 10,
    borderRadius: radius.pill,
    borderWidth: StyleSheet.hairlineWidth,
  },
});
