import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  ActivityIndicator,
  Platform,
} from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useLocalSearchParams, useRouter } from "expo-router";
import { ChevronLeft, Plus, Briefcase, ArrowRight } from "lucide-react-native";
import { useState } from "react";
import * as Haptics from "expo-haptics";

import { api } from "@/src/api";
import { useTheme, spacing, radius } from "@/src/theme";
import { StatusPill } from "@/src/components/StatusPill";

function fmtBRL(n: number) {
  if (n >= 1_000_000) return `R$ ${(n / 1_000_000).toFixed(1).replace(".", ",")}M`;
  if (n >= 1_000) return `R$ ${(n / 1_000).toFixed(0)}k`;
  return `R$ ${n}`;
}

export default function DealPicker() {
  const { trackId } = useLocalSearchParams<{ trackId: string }>();
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  const router = useRouter();
  const qc = useQueryClient();
  const [addingTo, setAddingTo] = useState<string | null>(null);

  const deals = useQuery({ queryKey: ["deals"], queryFn: api.deals });
  const track = useQuery({ queryKey: ["track", trackId], queryFn: () => api.track(trackId!) });

  const addMut = useMutation({
    mutationFn: ({ deal_id, track_id }: { deal_id: string; track_id: string }) =>
      api.addTrackToDeal(deal_id, track_id),
    onSuccess: (deal) => {
      qc.invalidateQueries({ queryKey: ["deals"] });
      qc.invalidateQueries({ queryKey: ["deal", deal.id] });
      router.replace(`/deal/${deal.id}`);
    },
  });

  async function pickExisting(dealId: string, isCustom: boolean) {
    if (Platform.OS !== "web") Haptics.selectionAsync();
    if (!trackId) return;
    if (!isCustom) {
      // Built-in briefings can't be mutated — tell user to use custom deals.
      // Workflow: we duplicate the briefing into a custom deal automatically.
      setAddingTo(dealId);
      try {
        const brief = deals.data?.find((d) => d.id === dealId);
        if (!brief) return;
        const created = await api.createDeal({
          client: brief.client,
          project: brief.project,
          brief: brief.brief,
          budget_brl: brief.budget_brl,
          media: brief.media,
          territory: brief.territory,
          duration_months: brief.duration_months,
          exclusivity: brief.exclusivity,
          status: brief.status,
        });
        await api.addTrackToDeal(created.id, trackId);
        qc.invalidateQueries({ queryKey: ["deals"] });
        router.replace(`/deal/${created.id}`);
      } finally {
        setAddingTo(null);
      }
      return;
    }
    setAddingTo(dealId);
    try {
      addMut.mutate({ deal_id: dealId, track_id: trackId });
    } finally {
      setAddingTo(null);
    }
  }

  return (
    <View style={[styles.root, { backgroundColor: colors.surface }]} testID="deal-picker">
      <View style={[styles.header, { paddingTop: insets.top + 8 }]}>
        <TouchableOpacity
          onPress={() => router.back()}
          activeOpacity={0.85}
          style={[styles.backBtn, { backgroundColor: colors.surfaceSecondary }]}
        >
          <ChevronLeft color={colors.onSurface} size={22} strokeWidth={2} />
        </TouchableOpacity>
        <View style={{ flex: 1 }}>
          <Text style={[styles.eyebrow, { color: colors.brandPrimary }]}>ADICIONAR AO DEAL</Text>
          <Text style={[styles.title, { color: colors.onSurface }]} numberOfLines={1}>
            {track.data ? `${track.data.title}` : "Carregando…"}
          </Text>
          {track.data && (
            <Text style={[styles.sub, { color: colors.muted }]} numberOfLines={1}>
              {track.data.artist} · {track.data.label}
            </Text>
          )}
        </View>
      </View>

      <ScrollView
        contentContainerStyle={{ padding: spacing.lg, paddingBottom: 60 }}
        showsVerticalScrollIndicator={false}
      >
        {/* Primary CTA: New Deal */}
        <TouchableOpacity
          testID="new-deal-cta"
          onPress={() =>
            router.push(`/new-deal?trackId=${trackId ?? ""}`)
          }
          activeOpacity={0.88}
          style={[styles.newCard, { backgroundColor: colors.brandPrimary }]}
        >
          <View style={[styles.newIcon, { backgroundColor: "rgba(255,255,255,0.14)" }]}>
            <Plus color={colors.onBrandPrimary} size={22} strokeWidth={2.4} />
          </View>
          <View style={{ flex: 1 }}>
            <Text style={[styles.newTitle, { color: colors.onBrandPrimary }]}>
              Criar novo deal
            </Text>
            <Text style={[styles.newSub, { color: "rgba(255,255,255,0.75)" }]}>
              Cliente, campanha, mídia, território — tudo em 1 formulário
            </Text>
          </View>
          <ArrowRight color={colors.onBrandPrimary} size={20} strokeWidth={2} />
        </TouchableOpacity>

        {/* Existing deals section */}
        <Text style={[styles.sectionLbl, { color: colors.muted }]}>
          OU ANEXAR A UM DEAL EXISTENTE
        </Text>

        {deals.isLoading && <ActivityIndicator color={colors.brandPrimary} />}

        {deals.data?.map((d) => {
          const isLoading = addingTo === d.id;
          return (
            <TouchableOpacity
              key={d.id}
              testID={`deal-pick-${d.id}`}
              onPress={() => pickExisting(d.id, !!d.custom)}
              disabled={isLoading}
              activeOpacity={0.85}
              style={[
                styles.dealCard,
                {
                  backgroundColor: colors.surfaceSecondary,
                  borderColor: colors.border,
                  opacity: isLoading ? 0.6 : 1,
                },
              ]}
            >
              <View style={styles.dealHead}>
                <View style={{ flex: 1 }}>
                  <Text style={[styles.client, { color: colors.muted }]}>
                    {d.client.toUpperCase()}
                  </Text>
                  <Text style={[styles.project, { color: colors.onSurface }]} numberOfLines={1}>
                    {d.project}
                  </Text>
                </View>
                <StatusPill kind={d.status} />
              </View>
              <Text style={[styles.brief, { color: colors.onSurfaceTertiary }]} numberOfLines={2}>
                {d.brief}
              </Text>
              <View style={styles.dealFooter}>
                <Text style={[styles.footMeta, { color: colors.muted }]}>
                  {fmtBRL(d.budget_brl)} · {d.media} · {d.territory}
                </Text>
                {isLoading ? (
                  <ActivityIndicator color={colors.brandPrimary} size="small" />
                ) : (
                  <Briefcase color={colors.brandPrimary} size={16} strokeWidth={2} />
                )}
              </View>
            </TouchableOpacity>
          );
        })}
      </ScrollView>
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
  title: { fontSize: 20, fontWeight: "700", letterSpacing: -0.4 },
  sub: { fontSize: 12, marginTop: 2 },

  newCard: {
    borderRadius: radius.lg,
    padding: spacing.lg,
    flexDirection: "row",
    alignItems: "center",
    gap: spacing.md,
  },
  newIcon: {
    width: 44,
    height: 44,
    borderRadius: 22,
    justifyContent: "center",
    alignItems: "center",
  },
  newTitle: { fontSize: 17, fontWeight: "800", letterSpacing: -0.3 },
  newSub: { fontSize: 12, marginTop: 2 },

  sectionLbl: {
    fontSize: 10,
    fontWeight: "800",
    letterSpacing: 2,
    marginTop: spacing.xxl,
    marginBottom: spacing.md,
  },

  dealCard: {
    borderWidth: StyleSheet.hairlineWidth,
    borderRadius: radius.lg,
    padding: spacing.lg,
    marginBottom: spacing.md,
  },
  dealHead: {
    flexDirection: "row",
    alignItems: "flex-start",
    gap: 10,
    marginBottom: spacing.md,
  },
  client: { fontSize: 10, fontWeight: "800", letterSpacing: 1.2, marginBottom: 4 },
  project: { fontSize: 16, fontWeight: "700", letterSpacing: -0.2 },
  brief: { fontSize: 13, lineHeight: 19 },
  dealFooter: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    marginTop: spacing.md,
    paddingTop: spacing.md,
    borderTopWidth: StyleSheet.hairlineWidth,
    borderTopColor: "rgba(255,255,255,0.06)",
  },
  footMeta: { fontSize: 11, letterSpacing: 0.3, flex: 1 },
});
