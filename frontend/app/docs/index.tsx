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
import { useRouter } from "expo-router";
import { ChevronLeft, ArrowRight, FileText, TrendingUp } from "lucide-react-native";

import { useTheme, spacing, radius } from "@/src/theme";

const BASE_URL = process.env.EXPO_PUBLIC_BACKEND_URL as string;

type DocItem = {
  slug: string;
  title: string;
  subtitle: string;
  kind: "tech" | "business";
  accent: string;
  available: boolean;
  html_url: string;
  pdf_url: string;
  pptx_url: string;
};

async function fetchDocs(): Promise<DocItem[]> {
  const res = await fetch(`${BASE_URL}/api/docs`);
  if (!res.ok) throw new Error("failed");
  return res.json();
}

export default function DocsIndex() {
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  const router = useRouter();
  const docs = useQuery({ queryKey: ["docs"], queryFn: fetchDocs });

  return (
    <View style={[styles.root, { backgroundColor: colors.surface }]} testID="docs-index">
      <View style={[styles.header, { paddingTop: insets.top + spacing.sm }]}>
        <TouchableOpacity
          testID="docs-back"
          onPress={() => (router.canGoBack() ? router.back() : router.replace("/(tabs)"))}
          activeOpacity={0.85}
          style={[styles.backBtn, { backgroundColor: colors.surfaceSecondary }]}
        >
          <ChevronLeft color={colors.onSurface} size={22} strokeWidth={2} />
        </TouchableOpacity>
      </View>

      <ScrollView
        contentContainerStyle={{ padding: spacing.lg, paddingBottom: 140 }}
        showsVerticalScrollIndicator={false}
      >
        <Text style={[styles.eyebrow, { color: colors.brandPrimary }]}>DOCUMENTS</Text>
        <Text style={[styles.title, { color: colors.onSurface }]}>Business case</Text>
        <Text style={[styles.sub, { color: colors.muted }]}>
          Specs técnica e comercial do Sync Radar — leia no app ou baixe em PDF/PPTX.
        </Text>

        <View style={{ marginTop: spacing.xxl, gap: spacing.md }}>
          {docs.isLoading && <ActivityIndicator color={colors.brandPrimary} />}
          {docs.data?.map((d) => (
            <TouchableOpacity
              key={d.slug}
              testID={`doc-card-${d.slug}`}
              onPress={() => router.push(`/docs/${d.slug}`)}
              activeOpacity={0.88}
              style={[
                styles.card,
                { backgroundColor: colors.surfaceSecondary, borderColor: colors.border },
              ]}
            >
              <View style={styles.cardTop}>
                <View style={[styles.iconChip, { backgroundColor: colors.brandTertiary }]}>
                  {d.kind === "tech" ? (
                    <FileText color={colors.brandPrimary} size={20} strokeWidth={2} />
                  ) : (
                    <TrendingUp color={colors.brandPrimary} size={20} strokeWidth={2} />
                  )}
                </View>
                <View style={{ flex: 1 }}>
                  <Text
                    style={[styles.kind, { color: colors.muted }]}
                  >
                    {d.kind === "tech" ? "TECHNICAL SPEC" : "COMMERCIAL SPEC"}
                  </Text>
                  <Text style={[styles.docTitle, { color: colors.onSurface }]}>
                    {d.title}
                  </Text>
                </View>
                <ArrowRight color={colors.muted} size={18} strokeWidth={1.8} />
              </View>
              <Text style={[styles.docSub, { color: colors.onSurfaceTertiary }]}>
                {d.subtitle}
              </Text>
              <View style={styles.formatRow}>
                <Format label="Read in-app" />
                <Format label="PDF" />
                <Format label="PPTX" />
              </View>
            </TouchableOpacity>
          ))}
        </View>
      </ScrollView>
    </View>
  );
}

function Format({ label }: { label: string }) {
  const { colors } = useTheme();
  return (
    <View style={[styles.fmt, { borderColor: colors.border }]}>
      <Text style={[styles.fmtTxt, { color: colors.onSurfaceTertiary }]}>{label}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1 },
  header: {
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
  title: { fontSize: 32, fontWeight: "700", letterSpacing: -0.8, marginTop: 6 },
  sub: { fontSize: 13, marginTop: 6, lineHeight: 19 },

  card: {
    borderRadius: radius.lg,
    borderWidth: StyleSheet.hairlineWidth,
    padding: spacing.lg,
  },
  cardTop: {
    flexDirection: "row",
    alignItems: "flex-start",
    gap: spacing.md,
    marginBottom: spacing.md,
  },
  iconChip: {
    width: 44,
    height: 44,
    borderRadius: 12,
    justifyContent: "center",
    alignItems: "center",
  },
  kind: {
    fontSize: 10,
    fontWeight: "800",
    letterSpacing: 1.5,
    marginBottom: 4,
  },
  docTitle: { fontSize: 20, fontWeight: "700", letterSpacing: -0.4 },
  docSub: { fontSize: 13, lineHeight: 19 },

  formatRow: {
    flexDirection: "row",
    gap: 6,
    marginTop: spacing.md,
  },
  fmt: {
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: 999,
    borderWidth: 1,
  },
  fmtTxt: { fontSize: 10, fontWeight: "700", letterSpacing: 0.6 },
});
