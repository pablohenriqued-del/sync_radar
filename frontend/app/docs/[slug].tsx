import {
  View,
  Text,
  StyleSheet,
  TouchableOpacity,
  ActivityIndicator,
  Platform,
  Linking,
  ScrollView,
} from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { useLocalSearchParams, useRouter, useFocusEffect } from "expo-router";
import { WebView } from "react-native-webview";
import { useCallback, useMemo, useState } from "react";
import * as Haptics from "expo-haptics";
import { useQuery } from "@tanstack/react-query";
import { ChevronLeft, Download, FileDown, Palette, Plus } from "lucide-react-native";

import { useTheme, spacing, radius } from "@/src/theme";
import { api, BrandSkin } from "@/src/api";

const BASE_URL = process.env.EXPO_PUBLIC_BACKEND_URL as string;

type Brand = BrandSkin;

const TITLES: Record<string, string> = {
  tecnica: "Especificação Técnica",
  comercial: "Especificação Comercial",
  mercado: "Market Opportunity",
  precos: "Pricing & Plans",
};

export default function DocViewer() {
  const { slug } = useLocalSearchParams<{ slug: string }>();
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  const router = useRouter();
  const [loading, setLoading] = useState(true);
  const [brandId, setBrandId] = useState<string>("sony");

  const brandsQuery = useQuery({ queryKey: ["branding"], queryFn: api.branding });
  const brands: Brand[] = brandsQuery.data ?? [];

  useFocusEffect(
    useCallback(() => {
      brandsQuery.refetch();
    }, [brandsQuery]),
  );

  const htmlUrl = useMemo(
    () => `${BASE_URL}/api/docs/${slug}?brand=${brandId}`,
    [slug, brandId],
  );
  const pdfUrl = `${BASE_URL}/api/docs/${slug}.pdf?brand=${brandId}`;
  const pptxUrl = `${BASE_URL}/api/docs/${slug}.pptx?brand=${brandId}`;

  async function download(url: string) {
    if (Platform.OS !== "web") Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Medium);
    await Linking.openURL(url);
  }

  function pick(b: string) {
    if (Platform.OS !== "web") Haptics.selectionAsync();
    setLoading(true);
    setBrandId(b);
  }

  const activeBrand = brands.find((b) => b.id === brandId);

  return (
    <View style={[styles.root, { backgroundColor: colors.surface }]} testID={`doc-view-${slug}`}>
      <View style={[styles.header, { paddingTop: insets.top + spacing.sm }]}>
        <TouchableOpacity
          testID="doc-back"
          onPress={() => router.back()}
          activeOpacity={0.85}
          style={[styles.backBtn, { backgroundColor: colors.surfaceSecondary }]}
        >
          <ChevronLeft color={colors.onSurface} size={22} strokeWidth={2} />
        </TouchableOpacity>
        <View style={{ flex: 1 }}>
          <Text style={[styles.title, { color: colors.onSurface }]} numberOfLines={1}>
            {TITLES[slug as string] ?? "Document"}
          </Text>
          {activeBrand && slug === "comercial" && (
            <Text style={[styles.liveTag, { color: colors.success }]}>● LIVE numbers</Text>
          )}
        </View>
      </View>

      {/* Brand picker */}
      <View style={styles.brandBarWrap}>
        <View style={styles.brandBarHeader}>
          <Palette color={colors.muted} size={12} strokeWidth={2} />
          <Text style={[styles.brandBarLbl, { color: colors.muted }]}>BRAND SKIN</Text>
        </View>
        <ScrollView
          horizontal
          showsHorizontalScrollIndicator={false}
          contentContainerStyle={styles.brandRow}
          style={{ height: 56, flexGrow: 0, flexShrink: 0 }}
        >
          {brands.map((b) => {
            const active = b.id === brandId;
            return (
              <TouchableOpacity
                key={b.id}
                testID={`brand-skin-${b.id}`}
                onPress={() => pick(b.id)}
                activeOpacity={0.85}
                style={[
                  styles.brandChip,
                  {
                    backgroundColor: active ? b.accent : colors.surfaceSecondary,
                    borderColor: active ? b.accent : colors.border,
                  },
                ]}
              >
                <View
                  style={[
                    styles.brandDot,
                    { backgroundColor: active ? "#FFFFFF" : b.accent },
                  ]}
                />
                <Text
                  style={[
                    styles.brandChipTxt,
                    { color: active ? "#FFFFFF" : colors.onSurfaceTertiary },
                  ]}
                >
                  {b.label}
                </Text>
              </TouchableOpacity>
            );
          })}
          <TouchableOpacity
            testID="brand-add"
            onPress={() => {
              if (Platform.OS !== "web") Haptics.selectionAsync();
              router.push("/brand-studio");
            }}
            activeOpacity={0.85}
            style={[
              styles.brandAddChip,
              {
                backgroundColor: colors.surfaceSecondary,
                borderColor: colors.border,
              },
            ]}
          >
            <Plus color={colors.onSurfaceTertiary} size={14} strokeWidth={2.2} />
            <Text
              style={[
                styles.brandChipTxt,
                { color: colors.onSurfaceTertiary },
              ]}
            >
              Custom
            </Text>
          </TouchableOpacity>
        </ScrollView>
      </View>

      <View style={{ flex: 1 }}>
        {Platform.OS === "web" ? (
          <iframe
            key={brandId}
            src={htmlUrl}
            style={{
              flex: 1,
              width: "100%",
              height: "100%",
              border: 0,
              backgroundColor: colors.surface,
            }}
            onLoad={() => setLoading(false)}
          />
        ) : (
          <WebView
            key={brandId}
            testID="doc-webview"
            source={{ uri: htmlUrl }}
            style={{ backgroundColor: colors.surface }}
            onLoadEnd={() => setLoading(false)}
            startInLoadingState
            renderLoading={() => (
              <View style={styles.loading}>
                <ActivityIndicator color={colors.brandPrimary} />
              </View>
            )}
          />
        )}
        {loading && Platform.OS === "web" && (
          <View style={styles.loading} pointerEvents="none">
            <ActivityIndicator color={colors.brandPrimary} />
          </View>
        )}
      </View>

      {/* Sticky download bar */}
      <View
        style={[
          styles.dlBar,
          {
            paddingBottom: insets.bottom + 12,
            backgroundColor: "rgba(3,3,3,0.94)",
            borderTopColor: colors.border,
          },
        ]}
      >
        <TouchableOpacity
          testID="dl-pdf"
          onPress={() => download(pdfUrl)}
          activeOpacity={0.88}
          style={[
            styles.dlBtn,
            { backgroundColor: colors.surfaceSecondary, borderColor: colors.border },
          ]}
        >
          <FileDown color={colors.onSurface} size={16} strokeWidth={2} />
          <Text style={[styles.dlTxt, { color: colors.onSurface }]}>PDF</Text>
        </TouchableOpacity>
        <TouchableOpacity
          testID="dl-pptx"
          onPress={() => download(pptxUrl)}
          activeOpacity={0.88}
          style={[
            styles.dlBtn,
            {
              backgroundColor: activeBrand?.accent ?? colors.brandPrimary,
              borderColor: activeBrand?.accent ?? colors.brandPrimary,
            },
          ]}
        >
          <Download color="#FFFFFF" size={16} strokeWidth={2.2} />
          <Text style={[styles.dlTxt, { color: "#FFFFFF" }]}>PPTX</Text>
        </TouchableOpacity>
      </View>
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
  title: { fontSize: 17, fontWeight: "700", letterSpacing: -0.3 },
  liveTag: { fontSize: 10, fontWeight: "800", letterSpacing: 1.4, marginTop: 2 },

  brandBarWrap: {
    borderTopWidth: StyleSheet.hairlineWidth,
    borderBottomWidth: StyleSheet.hairlineWidth,
    borderColor: "rgba(255,255,255,0.06)",
  },
  brandBarHeader: {
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    paddingHorizontal: spacing.lg,
    paddingTop: 10,
  },
  brandBarLbl: { fontSize: 10, fontWeight: "800", letterSpacing: 1.5 },
  brandRow: {
    paddingHorizontal: spacing.lg,
    gap: 8,
    alignItems: "center",
    height: 56,
  },
  brandChip: {
    flexShrink: 0,
    height: 36,
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
    paddingHorizontal: 14,
    borderRadius: 999,
    borderWidth: 1,
  },
  brandDot: {
    width: 8,
    height: 8,
    borderRadius: 4,
  },
  brandChipTxt: { fontSize: 12, fontWeight: "700", letterSpacing: 0.3 },
  brandAddChip: {
    flexShrink: 0,
    height: 36,
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    paddingHorizontal: 12,
    borderRadius: 999,
    borderWidth: 1,
    borderStyle: "dashed",
  },

  loading: {
    ...StyleSheet.absoluteFillObject,
    justifyContent: "center",
    alignItems: "center",
    backgroundColor: "#030303",
  },
  dlBar: {
    flexDirection: "row",
    gap: spacing.sm,
    paddingHorizontal: spacing.lg,
    paddingTop: 12,
    borderTopWidth: StyleSheet.hairlineWidth,
  },
  dlBtn: {
    flex: 1,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 8,
    paddingVertical: 14,
    borderRadius: radius.pill,
    borderWidth: 1,
  },
  dlTxt: { fontSize: 14, fontWeight: "800", letterSpacing: 0.3 },
});
