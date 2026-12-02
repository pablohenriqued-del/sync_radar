import { View, Text, StyleSheet, ScrollView, TouchableOpacity, Platform } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { useRouter } from "expo-router";
import * as Haptics from "expo-haptics";
import {
  Play,
  FileText,
  Shield,
  Palette,
  ArrowUpRight,
  Briefcase,
} from "lucide-react-native";

import { useTheme, spacing, radius } from "@/src/theme";

type Entry = {
  key: string;
  testID: string;
  eyebrow: string;
  title: string;
  subtitle: string;
  route: string;
  icon: React.ReactNode;
  accent?: boolean;
};

export default function BusinessTab() {
  const insets = useSafeAreaInsets();
  const router = useRouter();
  const { colors } = useTheme();

  const entries: Entry[] = [
    {
      key: "showcase",
      testID: "biz-showcase",
      eyebrow: "EXECUTIVE SHOWCASE · 2 MIN",
      title: "Veja o Sync Radar em vídeo",
      subtitle: "20 cenas narradas · todas as features · baixar PPTX",
      route: "/showcase",
      icon: <Play color="#FFFFFF" size={18} strokeWidth={2.4} fill="#FFFFFF" />,
      accent: true,
    },
    {
      key: "docs",
      testID: "biz-docs",
      eyebrow: "BUSINESS CASE",
      title: "Documentação executiva",
      subtitle: "Técnica · Comercial · Mercado · Preços — em PDF e PPTX",
      route: "/docs",
      icon: <FileText color={colors.brandPrimary} size={18} strokeWidth={2.2} />,
    },
    {
      key: "clearance",
      testID: "biz-clearance",
      eyebrow: "CLEARANCE",
      title: "Portal de direitos",
      subtitle: "Status jurídico · territórios · samples · conflitos",
      route: "/clearance",
      icon: <Shield color={colors.brandPrimary} size={18} strokeWidth={2.2} />,
    },
    {
      key: "studio",
      testID: "biz-studio",
      eyebrow: "BRAND STUDIO",
      title: "Crie uma skin custom",
      subtitle: "Nome + cor + capa · aplica em todos os docs",
      route: "/brand-studio",
      icon: <Palette color={colors.brandPrimary} size={18} strokeWidth={2.2} />,
    },
  ];

  return (
    <View style={[styles.root, { backgroundColor: colors.surface }]} testID="business-tab">
      <ScrollView
        contentContainerStyle={{
          paddingTop: insets.top + spacing.xl,
          paddingBottom: 140,
          paddingHorizontal: spacing.lg,
        }}
        showsVerticalScrollIndicator={false}
      >
        <View style={styles.headerRow}>
          <View style={[styles.headerIcon, { backgroundColor: colors.brandTertiary }]}>
            <Briefcase color={colors.brandPrimary} size={18} strokeWidth={2} />
          </View>
          <View>
            <Text style={[styles.eyebrow, { color: colors.brandPrimary }]}>BUSINESS SUITE</Text>
            <Text style={[styles.title, { color: colors.onSurface }]}>
              Materiais executivos
            </Text>
            <Text style={[styles.sub, { color: colors.muted }]}>
              Tudo que o rep precisa para apresentar, licenciar e fechar.
            </Text>
          </View>
        </View>

        <View style={{ height: spacing.xl }} />

        {entries.map((e) => (
          <TouchableOpacity
            key={e.key}
            testID={e.testID}
            onPress={() => {
              if (Platform.OS !== "web") Haptics.selectionAsync();
              router.push(e.route as any);
            }}
            activeOpacity={0.88}
            style={[
              styles.card,
              e.accent
                ? {
                    backgroundColor: colors.brandPrimary,
                    borderColor: colors.brandPrimary,
                  }
                : {
                    backgroundColor: colors.surfaceSecondary,
                    borderColor: colors.border,
                  },
            ]}
          >
            <View
              style={[
                styles.cardIcon,
                e.accent
                  ? { backgroundColor: "rgba(255,255,255,0.18)" }
                  : { backgroundColor: colors.brandTertiary },
              ]}
            >
              {e.icon}
            </View>
            <View style={{ flex: 1 }}>
              <Text
                style={[
                  styles.cardEyebrow,
                  { color: e.accent ? "rgba(255,255,255,0.86)" : colors.muted },
                ]}
              >
                {e.eyebrow}
              </Text>
              <Text
                style={[
                  styles.cardTitle,
                  { color: e.accent ? "#FFFFFF" : colors.onSurface },
                ]}
              >
                {e.title}
              </Text>
              <Text
                style={[
                  styles.cardSub,
                  { color: e.accent ? "rgba(255,255,255,0.86)" : colors.onSurfaceTertiary },
                ]}
              >
                {e.subtitle}
              </Text>
            </View>
            <ArrowUpRight
              color={e.accent ? "#FFFFFF" : colors.brandPrimary}
              size={18}
              strokeWidth={2.2}
            />
          </TouchableOpacity>
        ))}

        <Text style={[styles.footer, { color: colors.muted }]}>
          SYNC RADAR  ·  SONY MUSIC  ·  SOM LIVRE
        </Text>
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1 },
  headerRow: {
    flexDirection: "row",
    alignItems: "flex-start",
    gap: spacing.md,
  },
  headerIcon: {
    width: 44,
    height: 44,
    borderRadius: 14,
    justifyContent: "center",
    alignItems: "center",
  },
  eyebrow: { fontSize: 11, fontWeight: "800", letterSpacing: 2 },
  title: { fontSize: 26, fontWeight: "800", letterSpacing: -0.4, marginTop: 4 },
  sub: { fontSize: 13, marginTop: 6, maxWidth: 280 },

  card: {
    flexDirection: "row",
    alignItems: "center",
    gap: spacing.md,
    padding: spacing.lg,
    marginBottom: spacing.md,
    borderRadius: radius.lg,
    borderWidth: 1,
  },
  cardIcon: {
    width: 40,
    height: 40,
    borderRadius: 14,
    justifyContent: "center",
    alignItems: "center",
  },
  cardEyebrow: {
    fontSize: 10,
    fontWeight: "800",
    letterSpacing: 1.6,
  },
  cardTitle: {
    fontSize: 16,
    fontWeight: "800",
    letterSpacing: -0.3,
    marginTop: 4,
  },
  cardSub: {
    fontSize: 12,
    marginTop: 3,
    letterSpacing: 0.1,
  },
  footer: {
    marginTop: spacing.xl,
    textAlign: "center",
    fontSize: 10,
    fontWeight: "800",
    letterSpacing: 2.2,
  },
});
