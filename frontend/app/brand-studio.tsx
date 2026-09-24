import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  TextInput,
  ActivityIndicator,
  Image,
  Platform,
  Alert,
  Pressable,
} from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { useRouter } from "expo-router";
import { useMemo, useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import * as Haptics from "expo-haptics";
import {
  ChevronLeft,
  Palette,
  Sparkles,
  Trash2,
  Check,
  Wand2,
  ArrowRight,
} from "lucide-react-native";

import { useTheme, spacing, radius } from "@/src/theme";
import { api, BrandSkin } from "@/src/api";

const SWATCHES = [
  "#D91627", // sony red
  "#FF3B30",
  "#FF6B00", // vivid orange
  "#FFD60A", // gold
  "#32D74B", // green
  "#00A99D", // teal
  "#0A84FF", // apple blue
  "#0066FF", // deep blue
  "#5E5CE6", // indigo
  "#BF5AF2", // violet
  "#FF2D92", // magenta
  "#8E8E93", // graphite
];

function hexToRgba(hex: string, alpha = 0.16) {
  const h = hex.replace("#", "");
  const r = parseInt(h.slice(0, 2), 16);
  const g = parseInt(h.slice(2, 4), 16);
  const b = parseInt(h.slice(4, 6), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

export default function BrandStudio() {
  const insets = useSafeAreaInsets();
  const router = useRouter();
  const { colors } = useTheme();
  const qc = useQueryClient();

  const brands = useQuery({ queryKey: ["branding"], queryFn: api.branding });
  const covers = useQuery({ queryKey: ["covers"], queryFn: api.covers });

  const [label, setLabel] = useState("");
  const [tagline, setTagline] = useState("sync licensing intelligence");
  const [accent, setAccent] = useState("#FF6B00");
  const [coverId, setCoverId] = useState<string>("midnight-city");

  const customs = useMemo(
    () => (brands.data ?? []).filter((b) => b.custom),
    [brands.data],
  );
  const chosenCover = covers.data?.find((c) => c.id === coverId) ?? covers.data?.[0];

  const create = useMutation({
    mutationFn: () =>
      api.createCustomBrand({
        label: label.trim(),
        accent,
        tagline: tagline.trim(),
        hero_image: chosenCover?.url,
      }),
    onSuccess: (brand) => {
      qc.invalidateQueries({ queryKey: ["branding"] });
      setLabel("");
      if (Platform.OS !== "web")
        Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
      Alert.alert(
        "Brand pronta ✨",
        `"${brand.label}" já está disponível no seletor de skins dos docs.`,
        [
          { text: "Continuar aqui", style: "cancel" },
          {
            text: "Ver nos Docs",
            onPress: () => router.push("/docs"),
          },
        ],
      );
    },
    onError: () => {
      Alert.alert("Erro", "Não foi possível salvar a brand. Tente novamente.");
    },
  });

  const remove = useMutation({
    mutationFn: (id: string) => api.deleteCustomBrand(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["branding"] }),
  });

  function askRemove(b: BrandSkin) {
    Alert.alert("Remover brand?", `"${b.label}" será excluída das skins.`, [
      { text: "Cancelar", style: "cancel" },
      {
        text: "Remover",
        style: "destructive",
        onPress: () => remove.mutate(b.id),
      },
    ]);
  }

  const canSave =
    label.trim().length >= 2 && /^#[0-9A-Fa-f]{6}$/.test(accent) && !create.isPending;

  return (
    <View style={[styles.root, { backgroundColor: colors.surface }]} testID="brand-studio">
      {/* Header */}
      <View style={[styles.header, { paddingTop: insets.top + spacing.sm }]}>
        <TouchableOpacity
          testID="studio-back"
          onPress={() => (router.canGoBack() ? router.back() : router.replace("/(tabs)"))}
          activeOpacity={0.85}
          style={[styles.backBtn, { backgroundColor: colors.surfaceSecondary }]}
        >
          <ChevronLeft color={colors.onSurface} size={22} strokeWidth={2} />
        </TouchableOpacity>
        <View style={{ flex: 1 }}>
          <Text style={[styles.eyebrow, { color: accent }]}>BRAND STUDIO</Text>
          <Text style={[styles.title, { color: colors.onSurface }]}>
            Crie sua skin
          </Text>
        </View>
      </View>

      <ScrollView
        contentContainerStyle={{ paddingBottom: 180 }}
        showsVerticalScrollIndicator={false}
      >
        {/* Live Preview Cover */}
        <View style={[styles.previewWrap, { marginHorizontal: spacing.lg }]}>
          <View
            style={[
              styles.preview,
              { backgroundColor: "#010101", borderColor: colors.border },
            ]}
          >
            {chosenCover && (
              <Image
                source={{ uri: chosenCover.url }}
                style={styles.previewImg}
                resizeMode="cover"
              />
            )}
            <View
              style={[
                styles.previewScrim,
                {
                  backgroundColor: hexToRgba(accent, 0.35),
                },
              ]}
            />
            <View style={styles.previewOverlay}>
              <View style={styles.previewLogoRow}>
                <View style={[styles.previewDot, { backgroundColor: accent }]} />
                <Text style={styles.previewLogoLabel}>SYNC RADAR</Text>
                <View style={styles.previewDivider} />
                <Text style={styles.previewPartner}>
                  {(label || "SUA BRAND").toUpperCase()}
                </Text>
              </View>
              <View style={{ flex: 1 }} />
              <View style={[styles.previewRule, { backgroundColor: accent }]} />
              <Text style={[styles.previewKind, { color: accent }]}>
                MARKET OPPORTUNITY
              </Text>
              <Text style={styles.previewH1} numberOfLines={2}>
                Every catalog{"\n"}moment, found.
              </Text>
              <Text style={styles.previewTagline}>
                {tagline || "sync licensing intelligence"}
              </Text>
            </View>
          </View>
          <View style={styles.previewCaption}>
            <Sparkles color={colors.muted} size={12} strokeWidth={2} />
            <Text style={[styles.previewCaptionTxt, { color: colors.muted }]}>
              Live preview · aplica em PDF & PPTX
            </Text>
          </View>
        </View>

        {/* Name */}
        <Section title="Nome da brand">
          <TextInput
            testID="studio-label"
            value={label}
            onChangeText={setLabel}
            placeholder="Ex: Nike, Coca-Cola, Netflix"
            placeholderTextColor={colors.muted}
            maxLength={40}
            style={[
              styles.input,
              {
                backgroundColor: colors.surfaceSecondary,
                borderColor: colors.border,
                color: colors.onSurface,
              },
            ]}
          />
        </Section>

        {/* Tagline */}
        <Section title="Tagline (opcional)">
          <TextInput
            testID="studio-tagline"
            value={tagline}
            onChangeText={setTagline}
            placeholder="sync licensing intelligence"
            placeholderTextColor={colors.muted}
            maxLength={80}
            style={[
              styles.input,
              {
                backgroundColor: colors.surfaceSecondary,
                borderColor: colors.border,
                color: colors.onSurface,
              },
            ]}
          />
        </Section>

        {/* Color */}
        <Section title="Cor de acento">
          <View style={styles.swatchGrid}>
            {SWATCHES.map((c) => {
              const active = c.toUpperCase() === accent.toUpperCase();
              return (
                <TouchableOpacity
                  key={c}
                  testID={`swatch-${c}`}
                  onPress={() => {
                    setAccent(c);
                    if (Platform.OS !== "web") Haptics.selectionAsync();
                  }}
                  activeOpacity={0.85}
                  style={[
                    styles.swatch,
                    {
                      backgroundColor: c,
                      borderColor: active ? colors.onSurface : "transparent",
                    },
                  ]}
                >
                  {active && <Check color="#fff" size={16} strokeWidth={2.6} />}
                </TouchableOpacity>
              );
            })}
          </View>
          <View style={styles.hexRow}>
            <View
              style={[
                styles.hexPreview,
                { backgroundColor: accent, borderColor: colors.border },
              ]}
            />
            <TextInput
              testID="studio-hex"
              value={accent}
              onChangeText={(t) => {
                const v = t.startsWith("#") ? t : `#${t}`;
                setAccent(v.slice(0, 7).toUpperCase());
              }}
              maxLength={7}
              autoCapitalize="characters"
              style={[
                styles.hexInput,
                {
                  backgroundColor: colors.surfaceSecondary,
                  borderColor: colors.border,
                  color: colors.onSurface,
                },
              ]}
            />
          </View>
        </Section>

        {/* Cover */}
        <Section title="Cover">
          <ScrollView
            horizontal
            showsHorizontalScrollIndicator={false}
            contentContainerStyle={styles.coverRow}
          >
            {covers.data?.map((c) => {
              const active = c.id === coverId;
              return (
                <TouchableOpacity
                  key={c.id}
                  testID={`cover-${c.id}`}
                  onPress={() => {
                    setCoverId(c.id);
                    if (Platform.OS !== "web") Haptics.selectionAsync();
                  }}
                  activeOpacity={0.88}
                  style={[
                    styles.coverCard,
                    {
                      borderColor: active ? accent : colors.border,
                      borderWidth: active ? 2 : 1,
                    },
                  ]}
                >
                  <Image source={{ uri: c.url }} style={styles.coverImg} />
                  <View
                    style={[
                      styles.coverLbl,
                      { backgroundColor: "rgba(0,0,0,0.55)" },
                    ]}
                  >
                    <Text style={styles.coverLblTxt}>{c.label}</Text>
                  </View>
                </TouchableOpacity>
              );
            })}
          </ScrollView>
        </Section>

        {/* Existing customs */}
        {customs.length > 0 && (
          <Section title={`Suas brands (${customs.length})`}>
            <View style={{ gap: spacing.sm }}>
              {customs.map((b) => (
                <View
                  key={b.id}
                  style={[
                    styles.customRow,
                    { backgroundColor: colors.surfaceSecondary, borderColor: colors.border },
                  ]}
                >
                  <View
                    style={[styles.customDot, { backgroundColor: b.accent }]}
                  />
                  <View style={{ flex: 1 }}>
                    <Text style={[styles.customLabel, { color: colors.onSurface }]}>
                      {b.label}
                    </Text>
                    <Text style={[styles.customMeta, { color: colors.muted }]}>
                      {b.accent} · {b.tagline}
                    </Text>
                  </View>
                  <TouchableOpacity
                    testID={`delete-brand-${b.id}`}
                    onPress={() => askRemove(b)}
                    activeOpacity={0.85}
                    style={[
                      styles.trashBtn,
                      { backgroundColor: colors.surface, borderColor: colors.border },
                    ]}
                  >
                    <Trash2 color={colors.error} size={16} strokeWidth={2} />
                  </TouchableOpacity>
                </View>
              ))}
            </View>
          </Section>
        )}

        {/* Docs link hint */}
        <View style={{ paddingHorizontal: spacing.lg, marginTop: spacing.xl }}>
          <Pressable
            onPress={() => router.push("/docs")}
            style={({ pressed }) => [
              styles.docsHint,
              {
                backgroundColor: colors.surfaceSecondary,
                borderColor: colors.border,
                opacity: pressed ? 0.8 : 1,
              },
            ]}
          >
            <Palette color={accent} size={16} strokeWidth={2} />
            <Text style={[styles.docsHintTxt, { color: colors.onSurfaceTertiary }]}>
              Aplique sua skin em Technical, Commercial, Market & Pricing.
            </Text>
            <ArrowRight color={colors.muted} size={16} strokeWidth={2} />
          </Pressable>
        </View>
      </ScrollView>

      {/* Sticky Save */}
      <View
        style={[
          styles.saveBar,
          {
            paddingBottom: insets.bottom + 12,
            backgroundColor: "rgba(3,3,3,0.94)",
            borderTopColor: colors.border,
          },
        ]}
      >
        <TouchableOpacity
          testID="studio-save"
          onPress={() => canSave && create.mutate()}
          activeOpacity={0.88}
          disabled={!canSave}
          style={[
            styles.saveBtn,
            {
              backgroundColor: canSave ? accent : colors.surfaceSecondary,
              opacity: canSave ? 1 : 0.55,
            },
          ]}
        >
          {create.isPending ? (
            <ActivityIndicator color="#fff" />
          ) : (
            <>
              <Wand2 color="#FFFFFF" size={16} strokeWidth={2.2} />
              <Text style={styles.saveTxt}>Criar brand skin</Text>
            </>
          )}
        </TouchableOpacity>
      </View>
    </View>
  );
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  const { colors } = useTheme();
  return (
    <View style={{ paddingHorizontal: spacing.lg, marginTop: spacing.xl }}>
      <Text style={[styles.sectionTitle, { color: colors.muted }]}>
        {title.toUpperCase()}
      </Text>
      {children}
    </View>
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
  title: { fontSize: 22, fontWeight: "700", letterSpacing: -0.4, marginTop: 2 },

  // Preview
  previewWrap: { marginTop: spacing.sm },
  preview: {
    height: 260,
    borderRadius: radius.lg,
    overflow: "hidden",
    borderWidth: StyleSheet.hairlineWidth,
  },
  previewImg: {
    ...StyleSheet.absoluteFillObject,
    opacity: 0.6,
  },
  previewScrim: {
    ...StyleSheet.absoluteFillObject,
  },
  previewOverlay: {
    flex: 1,
    padding: spacing.lg,
    justifyContent: "flex-end",
    backgroundColor: "rgba(0,0,0,0.35)",
  },
  previewLogoRow: {
    position: "absolute",
    top: spacing.md,
    left: spacing.md,
    right: spacing.md,
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
  },
  previewDot: { width: 8, height: 8, borderRadius: 4 },
  previewLogoLabel: {
    color: "#FFFFFF",
    fontSize: 10,
    fontWeight: "800",
    letterSpacing: 2,
  },
  previewDivider: {
    width: 1,
    height: 12,
    backgroundColor: "rgba(255,255,255,0.3)",
  },
  previewPartner: {
    color: "#FFFFFF",
    fontSize: 12,
    fontWeight: "900",
    letterSpacing: 2.5,
  },
  previewRule: { width: 28, height: 3, borderRadius: 2, marginBottom: 8 },
  previewKind: {
    fontSize: 10,
    fontWeight: "800",
    letterSpacing: 2.4,
    marginBottom: 6,
  },
  previewH1: {
    color: "#FFFFFF",
    fontSize: 32,
    fontWeight: "800",
    letterSpacing: -1.1,
    lineHeight: 34,
  },
  previewTagline: {
    color: "#e5e5e7",
    fontSize: 12,
    marginTop: 6,
  },
  previewCaption: {
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    marginTop: 10,
    paddingHorizontal: 4,
  },
  previewCaptionTxt: { fontSize: 11, fontWeight: "600", letterSpacing: 0.3 },

  // Sections
  sectionTitle: {
    fontSize: 10,
    fontWeight: "800",
    letterSpacing: 1.6,
    marginBottom: spacing.sm,
  },
  input: {
    borderWidth: StyleSheet.hairlineWidth,
    borderRadius: radius.md,
    paddingHorizontal: spacing.md,
    paddingVertical: 14,
    fontSize: 15,
    fontWeight: "500",
  },
  swatchGrid: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 10,
  },
  swatch: {
    width: 40,
    height: 40,
    borderRadius: 20,
    justifyContent: "center",
    alignItems: "center",
    borderWidth: 2,
  },
  hexRow: {
    flexDirection: "row",
    gap: spacing.sm,
    marginTop: spacing.md,
    alignItems: "center",
  },
  hexPreview: {
    width: 44,
    height: 44,
    borderRadius: 12,
    borderWidth: StyleSheet.hairlineWidth,
  },
  hexInput: {
    flex: 1,
    borderWidth: StyleSheet.hairlineWidth,
    borderRadius: radius.md,
    paddingHorizontal: spacing.md,
    paddingVertical: 12,
    fontSize: 15,
    fontFamily: Platform.select({ ios: "Menlo", android: "monospace", default: "monospace" }),
    fontWeight: "700",
    letterSpacing: 1,
  },

  // Covers
  coverRow: { gap: spacing.sm, paddingRight: spacing.lg },
  coverCard: {
    width: 130,
    height: 90,
    borderRadius: radius.md,
    overflow: "hidden",
  },
  coverImg: { width: "100%", height: "100%" },
  coverLbl: {
    position: "absolute",
    bottom: 0,
    left: 0,
    right: 0,
    paddingHorizontal: 8,
    paddingVertical: 4,
  },
  coverLblTxt: {
    color: "#FFFFFF",
    fontSize: 10,
    fontWeight: "700",
    letterSpacing: 0.5,
  },

  // Custom rows
  customRow: {
    flexDirection: "row",
    alignItems: "center",
    gap: spacing.md,
    padding: spacing.md,
    borderRadius: radius.md,
    borderWidth: StyleSheet.hairlineWidth,
  },
  customDot: { width: 14, height: 14, borderRadius: 7 },
  customLabel: { fontSize: 14, fontWeight: "700", letterSpacing: -0.2 },
  customMeta: { fontSize: 11, marginTop: 2, letterSpacing: 0.2 },
  trashBtn: {
    width: 36,
    height: 36,
    borderRadius: 18,
    justifyContent: "center",
    alignItems: "center",
    borderWidth: StyleSheet.hairlineWidth,
  },

  // Docs hint
  docsHint: {
    flexDirection: "row",
    alignItems: "center",
    gap: spacing.md,
    padding: spacing.md,
    borderRadius: radius.md,
    borderWidth: StyleSheet.hairlineWidth,
  },
  docsHintTxt: { flex: 1, fontSize: 13, fontWeight: "600" },

  // Save bar
  saveBar: {
    position: "absolute",
    bottom: 0,
    left: 0,
    right: 0,
    paddingHorizontal: spacing.lg,
    paddingTop: 12,
    borderTopWidth: StyleSheet.hairlineWidth,
  },
  saveBtn: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 8,
    paddingVertical: 16,
    borderRadius: radius.pill,
  },
  saveTxt: {
    color: "#FFFFFF",
    fontSize: 15,
    fontWeight: "800",
    letterSpacing: 0.4,
  },
});
