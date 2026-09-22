import {
  View,
  Text,
  StyleSheet,
  TouchableOpacity,
  ActivityIndicator,
  Platform,
  Linking,
} from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { useLocalSearchParams, useRouter } from "expo-router";
import { WebView } from "react-native-webview";
import { useState } from "react";
import * as Haptics from "expo-haptics";
import { ChevronLeft, Download, FileDown } from "lucide-react-native";

import { useTheme, spacing, radius } from "@/src/theme";

const BASE_URL = process.env.EXPO_PUBLIC_BACKEND_URL as string;

const TITLES: Record<string, string> = {
  tecnica: "Especificação Técnica",
  comercial: "Especificação Comercial",
};

export default function DocViewer() {
  const { slug } = useLocalSearchParams<{ slug: string }>();
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  const router = useRouter();
  const [loading, setLoading] = useState(true);

  const htmlUrl = `${BASE_URL}/api/docs/${slug}`;
  const pdfUrl = `${BASE_URL}/api/docs/${slug}.pdf`;
  const pptxUrl = `${BASE_URL}/api/docs/${slug}.pptx`;

  async function download(url: string) {
    if (Platform.OS !== "web") Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Medium);
    await Linking.openURL(url);
  }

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
        <Text style={[styles.title, { color: colors.onSurface }]} numberOfLines={1}>
          {TITLES[slug as string] ?? "Document"}
        </Text>
      </View>

      <View style={{ flex: 1 }}>
        {Platform.OS === "web" ? (
          <iframe
            src={htmlUrl}
            style={{
              flex: 1,
              width: "100%",
              height: "100%",
              border: 0,
              backgroundColor: "#030303",
            }}
            onLoad={() => setLoading(false)}
          />
        ) : (
          <WebView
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
          style={[styles.dlBtn, { backgroundColor: colors.surfaceSecondary, borderColor: colors.border }]}
        >
          <FileDown color={colors.onSurface} size={16} strokeWidth={2} />
          <Text style={[styles.dlTxt, { color: colors.onSurface }]}>PDF</Text>
        </TouchableOpacity>
        <TouchableOpacity
          testID="dl-pptx"
          onPress={() => download(pptxUrl)}
          activeOpacity={0.88}
          style={[styles.dlBtn, { backgroundColor: colors.brandPrimary, borderColor: colors.brandPrimary }]}
        >
          <Download color={colors.onBrandPrimary} size={16} strokeWidth={2.2} />
          <Text style={[styles.dlTxt, { color: colors.onBrandPrimary }]}>PPTX</Text>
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
  title: { fontSize: 17, fontWeight: "700", letterSpacing: -0.3, flex: 1 },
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
