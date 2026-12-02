import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  TextInput,
  ActivityIndicator,
  Platform,
  Alert,
} from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { useQuery } from "@tanstack/react-query";
import { useLocalSearchParams, useRouter } from "expo-router";
import { useEffect, useState } from "react";
import { BlurView } from "expo-blur";
import * as Haptics from "expo-haptics";
import { ChevronLeft, CheckCircle2, Save } from "lucide-react-native";

import { api, LicenseQuote } from "@/src/api";
import { useTheme, spacing, radius } from "@/src/theme";

const TERRITORIES = [
  { id: "brasil", label: "Brasil" },
  { id: "brasil-lusofonia", label: "Brasil + Lusofonia" },
  { id: "latam", label: "LATAM" },
  { id: "mundial", label: "Mundial" },
] as const;

const MEDIAS = [
  { id: "tv-aberta", label: "TV Aberta" },
  { id: "tv-fechada", label: "TV Fechada" },
  { id: "digital", label: "Digital" },
  { id: "redes-sociais", label: "Redes Sociais" },
  { id: "cinema", label: "Cinema" },
  { id: "ooh", label: "OOH" },
  { id: "streaming", label: "Streaming" },
  { id: "game", label: "Game" },
  { id: "radio", label: "Rádio" },
] as const;

const DURATIONS = [
  { m: 3, label: "3 meses" },
  { m: 6, label: "6 meses" },
  { m: 12, label: "1 ano" },
  { m: 24, label: "2 anos" },
  { m: 60, label: "5 anos" },
] as const;

const EXCLUSIVITIES = [
  { id: "não-exclusivo", label: "Não-exclusivo" },
  { id: "exclusivo-categoria", label: "Exclusivo por categoria" },
  { id: "totalmente-exclusivo", label: "Totalmente exclusivo" },
] as const;

function formatBRL(n: number) {
  if (n >= 1_000_000) return `R$ ${(n / 1_000_000).toFixed(2).replace(".", ",")}M`;
  if (n >= 1_000) return `R$ ${(n / 1_000).toFixed(0)}k`;
  return `R$ ${n.toLocaleString("pt-BR")}`;
}

export default function LicenseCalculator() {
  const { id, dealId } = useLocalSearchParams<{ id: string; dealId?: string }>();
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  const router = useRouter();

  const track = useQuery({ queryKey: ["track", id], queryFn: () => api.track(id!) });
  const deal = useQuery({
    queryKey: ["deal", dealId],
    queryFn: () => api.deal(dealId!),
    enabled: !!dealId,
  });

  const [territory, setTerritory] = useState<string>("brasil");
  const [media, setMedia] = useState<string>("digital");
  const [duration, setDuration] = useState<number>(12);
  const [exclusivity, setExclusivity] = useState<string>("não-exclusivo");

  const [quote, setQuote] = useState<LicenseQuote | null>(null);
  const [loadingQuote, setLoadingQuote] = useState(false);
  const [saved, setSaved] = useState(false);
  const [saving, setSaving] = useState(false);
  const [optionLabel, setOptionLabel] = useState("Opção 1");
  const [note, setNote] = useState("");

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
      .catch(() => {})
      .finally(() => {
        if (!cancelled) setLoadingQuote(false);
      });
    return () => {
      cancelled = true;
    };
  }, [id, territory, media, duration, exclusivity]);

  // Pré-popula com a próxima opção disponível quando há um deal
  useEffect(() => {
    if (!deal.data || !id) return;
    const existing = (deal.data.saved_quotes || []).filter((q) => q.track_id === id);
    setOptionLabel(`Opção ${existing.length + 1}`);
  }, [deal.data, id]);

  function change<T>(setter: (v: T) => void, val: T) {
    if (Platform.OS !== "web") Haptics.selectionAsync();
    setter(val);
  }

  async function saveAsOption() {
    if (!quote || !id) return;
    if (!dealId) {
      Alert.alert(
        "Sem deal selecionado",
        "Esta cotação precisa ser anexada a um deal. Volte e selecione um deal antes de salvar.",
      );
      return;
    }
    if (Platform.OS !== "web")
      Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
    setSaving(true);
    try {
      await api.saveQuoteToDeal(dealId, {
        track_id: id,
        option_label: optionLabel.trim() || "Opção",
        territory,
        media,
        duration_months: duration,
        exclusivity,
        low_brl: quote.low_brl,
        mid_brl: quote.mid_brl,
        high_brl: quote.high_brl,
        note: note.trim() || null,
      });
      setSaved(true);
      setTimeout(() => {
        router.replace(`/deal/${dealId}`);
      }, 900);
    } catch (e) {
      Alert.alert("Não foi possível salvar", String((e as Error).message ?? e));
    } finally {
      setSaving(false);
    }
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
          <Text style={[styles.eyebrow, { color: colors.brandPrimary }]}>LICENSE QUOTE</Text>
          <Text style={[styles.title, { color: colors.onSurface }]} numberOfLines={1}>
            {t?.title ?? "…"}
          </Text>
          {!!deal.data && (
            <Text style={[styles.sub, { color: colors.muted }]} numberOfLines={1}>
              Deal: {deal.data.project}
            </Text>
          )}
        </View>
      </View>

      <ScrollView
        contentContainerStyle={{ paddingBottom: 220, paddingHorizontal: spacing.lg }}
        showsVerticalScrollIndicator={false}
      >
        {/* Big price */}
        <View
          style={[
            styles.priceCard,
            { backgroundColor: colors.surfaceSecondary, borderColor: colors.border },
          ]}
        >
          <Text style={[styles.priceLbl, { color: colors.muted }]}>FEE ESTIMADO</Text>
          {loadingQuote || !quote ? (
            <ActivityIndicator color={colors.brandPrimary} style={{ marginTop: spacing.md }} />
          ) : (
            <>
              <Text style={[styles.priceBig, { color: colors.onSurface }]}>
                {formatBRL(quote.mid_brl)}
              </Text>
              <Text style={[styles.priceRange, { color: colors.muted }]}>
                Faixa: {formatBRL(quote.low_brl)} – {formatBRL(quote.high_brl)}
              </Text>
              <View style={styles.multRow}>
                <View style={styles.multCell}>
                  <Text style={[styles.multLbl, { color: colors.muted }]}>TERRITÓRIO</Text>
                  <Text style={[styles.multVal, { color: colors.onSurface }]}>
                    ×{quote.breakdown.territory.toFixed(2)}
                  </Text>
                </View>
                <View style={styles.multCell}>
                  <Text style={[styles.multLbl, { color: colors.muted }]}>MÍDIA</Text>
                  <Text style={[styles.multVal, { color: colors.onSurface }]}>
                    ×{quote.breakdown.media.toFixed(2)}
                  </Text>
                </View>
                <View style={styles.multCell}>
                  <Text style={[styles.multLbl, { color: colors.muted }]}>PRAZO</Text>
                  <Text style={[styles.multVal, { color: colors.onSurface }]}>
                    ×{quote.breakdown.duration.toFixed(2)}
                  </Text>
                </View>
                <View style={styles.multCell}>
                  <Text style={[styles.multLbl, { color: colors.muted }]}>EXCLUS.</Text>
                  <Text style={[styles.multVal, { color: colors.onSurface }]}>
                    ×{quote.breakdown.exclusivity.toFixed(2)}
                  </Text>
                </View>
              </View>
            </>
          )}
        </View>

        <Group label="Território">
          <ChipRow
            options={TERRITORIES}
            selected={territory}
            onSelect={(v) => change(setTerritory, v)}
            testPrefix="terr"
          />
        </Group>

        <Group label="Mídia">
          <ChipRow
            options={MEDIAS}
            selected={media}
            onSelect={(v) => change(setMedia, v)}
            testPrefix="media"
          />
        </Group>

        <Group label="Prazo">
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

        <Group label="Exclusividade">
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

        {/* Save as option form */}
        <Group label="Salvar esta proposta para o cliente">
          <TextInput
            value={optionLabel}
            onChangeText={setOptionLabel}
            placeholder="Ex: Opção 1 — mais em conta"
            placeholderTextColor={colors.muted}
            style={[
              styles.input,
              { color: colors.onSurface, backgroundColor: colors.surfaceSecondary, borderColor: colors.border },
            ]}
          />
          <TextInput
            value={note}
            onChangeText={setNote}
            placeholder="Observação opcional para o cliente"
            placeholderTextColor={colors.muted}
            multiline
            style={[
              styles.input,
              styles.multi,
              { color: colors.onSurface, backgroundColor: colors.surfaceSecondary, borderColor: colors.border },
            ]}
          />
        </Group>
      </ScrollView>

      {/* Sticky glass footer */}
      <View style={[styles.footer, { paddingBottom: insets.bottom + 12 }]}>
        <BlurView tint="dark" intensity={70} style={StyleSheet.absoluteFill} />
        <View style={{ ...StyleSheet.absoluteFillObject, backgroundColor: "rgba(3,3,3,0.6)" }} />
        <View style={styles.footerInner}>
          <View style={{ flex: 1 }}>
            <Text style={[styles.footLbl, { color: colors.muted }]}>COTAÇÃO</Text>
            <Text style={[styles.footVal, { color: colors.onSurface }]}>
              {quote ? formatBRL(quote.mid_brl) : "…"}
            </Text>
          </View>
          <TouchableOpacity
            testID="save-quote"
            onPress={saveAsOption}
            disabled={saving || !quote}
            activeOpacity={0.88}
            style={[
              styles.finalize,
              { backgroundColor: saved ? colors.success : colors.brandPrimary, opacity: saving ? 0.7 : 1 },
            ]}
          >
            {saving ? (
              <ActivityIndicator color={colors.onBrandPrimary} />
            ) : saved ? (
              <>
                <CheckCircle2 color={colors.onBrandPrimary} size={18} strokeWidth={2.2} />
                <Text style={[styles.finalizeTxt, { color: colors.onBrandPrimary }]}>Salvo!</Text>
              </>
            ) : (
              <>
                <Save color={colors.onBrandPrimary} size={16} strokeWidth={2.2} />
                <Text style={[styles.finalizeTxt, { color: colors.onBrandPrimary }]}>
                  {dealId ? "Salvar como opção" : "Precisa de deal"}
                </Text>
              </>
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
  sub: { fontSize: 12, marginTop: 2 },

  priceCard: {
    borderWidth: StyleSheet.hairlineWidth,
    borderRadius: radius.lg,
    padding: spacing.xl,
    marginTop: spacing.md,
  },
  priceLbl: { fontSize: 10, fontWeight: "800", letterSpacing: 2 },
  priceBig: { fontSize: 44, fontWeight: "700", letterSpacing: -1.4, marginTop: spacing.sm },
  priceRange: { fontSize: 13, marginTop: 4 },
  multRow: { flexDirection: "row", marginTop: spacing.xl, gap: spacing.md },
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

  input: {
    borderWidth: StyleSheet.hairlineWidth,
    borderRadius: radius.md,
    padding: spacing.md,
    fontSize: 14,
    marginBottom: 8,
  },
  multi: { minHeight: 70, textAlignVertical: "top" },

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
    paddingHorizontal: 18,
    paddingVertical: 14,
    borderRadius: 999,
  },
  finalizeTxt: { fontSize: 13, fontWeight: "800", letterSpacing: 0.3 },
});
