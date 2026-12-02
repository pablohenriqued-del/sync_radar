import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  ActivityIndicator,
  Platform,
  Alert,
} from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useRouter } from "expo-router";
import { useMemo, useState, useEffect } from "react";
import { Plus, CalendarDays, MoveRight } from "lucide-react-native";
import * as Haptics from "expo-haptics";

import { api, Deal } from "@/src/api";
import { useTheme, spacing, radius } from "@/src/theme";

const COLUMNS: { id: string; label: string; status: string; short: string }[] = [
  { id: "urgente", label: "Urgentes", status: "urgente", short: "Urgente" },
  { id: "em-negociação", label: "Em negociação", status: "em-negociação", short: "Em neg." },
  { id: "shortlist", label: "Shortlist", status: "shortlist", short: "Shortlist" },
  { id: "fechado", label: "Fechados", status: "fechado", short: "Fechado" },
];

function formatBRL(n: number) {
  if (n >= 1_000_000) return `R$ ${(n / 1_000_000).toFixed(1).replace(".", ",")}M`;
  if (n >= 1_000) return `R$ ${(n / 1_000).toFixed(0)}k`;
  return `R$ ${n}`;
}

function daysUntil(dateStr?: string | null) {
  if (!dateStr) return null;
  try {
    const d = new Date(dateStr + "T00:00:00").getTime();
    return Math.ceil((d - Date.now()) / 86_400_000);
  } catch {
    return null;
  }
}

export default function DealsKanban() {
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  const router = useRouter();
  const qc = useQueryClient();

  const deals = useQuery({ queryKey: ["deals"], queryFn: api.deals });

  const move = useMutation({
    mutationFn: ({ id, status }: { id: string; status: string }) =>
      api.updateDeal(id, { status }),
    onMutate: async ({ id, status }) => {
      // Optimistic update — faz o card andar imediatamente de coluna
      await qc.cancelQueries({ queryKey: ["deals"] });
      const prev = qc.getQueryData<Deal[]>(["deals"]);
      if (prev) {
        qc.setQueryData<Deal[]>(
          ["deals"],
          prev.map((d) => (d.id === id ? { ...d, status } : d)),
        );
      }
      if (Platform.OS !== "web") Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Medium);
      return { prev };
    },
    onError: (_err, _vars, ctx) => {
      if (ctx?.prev) qc.setQueryData(["deals"], ctx.prev);
      Alert.alert("Não foi possível mover", "Tente novamente.");
    },
    onSettled: () => qc.invalidateQueries({ queryKey: ["deals"] }),
  });

  const grouped = useMemo(() => {
    const out: Record<string, Deal[]> = {
      urgente: [],
      "em-negociação": [],
      shortlist: [],
      fechado: [],
    };
    (deals.data ?? []).forEach((d) => {
      const key = out[d.status] !== undefined ? d.status : "em-negociação";
      out[key].push(d);
    });
    return out;
  }, [deals.data]);

  function requestMove(deal: Deal) {
    if (!deal.custom) {
      Alert.alert(
        "Não é possível mover",
        "Este é um briefing modelo. Anexe uma faixa primeiro para transformar em deal editável.",
      );
      return;
    }
    const others = COLUMNS.filter((c) => c.status !== deal.status);
    if (Platform.OS === "web") {
      const label = globalThis.window?.prompt(
        `Mover "${deal.project}" para qual etapa?\n${others
          .map((c, i) => `${i + 1}. ${c.label}`)
          .join("\n")}\n\nDigite 1 a ${others.length}:`,
        "1",
      );
      const idx = parseInt(label ?? "", 10) - 1;
      if (!Number.isNaN(idx) && others[idx]) {
        move.mutate({ id: deal.id, status: others[idx].status });
      }
      return;
    }
    Alert.alert("Mover deal", `Para onde levar "${deal.project}"?`, [
      ...others.map((c) => ({
        text: c.label,
        onPress: () => move.mutate({ id: deal.id, status: c.status }),
      })),
      { text: "Cancelar", style: "cancel" as const },
    ]);
  }

  return (
    <View style={[styles.root, { backgroundColor: colors.surface }]} testID="deals-kanban">
      <View style={{ paddingTop: insets.top, paddingHorizontal: spacing.lg }}>
        <View style={styles.headerRow}>
          <View style={{ flex: 1 }}>
            <Text style={[styles.eyebrow, { color: colors.brandPrimary }]}>DEAL PIPELINE</Text>
            <Text style={[styles.title, { color: colors.onSurface }]}>Kanban</Text>
            <Text style={[styles.sub, { color: colors.muted }]}>
              Toque “Mover” em qualquer card para mudar de coluna. Deals com deadline ≤ 7 dias ficam destacados.
            </Text>
          </View>
          <TouchableOpacity
            testID="new-deal-fab"
            onPress={() => router.push("/new-deal")}
            activeOpacity={0.88}
            style={[styles.newBtn, { backgroundColor: colors.brandPrimary }]}
          >
            <Plus color={colors.onBrandPrimary} size={18} strokeWidth={2.4} />
            <Text style={[styles.newTxt, { color: colors.onBrandPrimary }]}>Novo Deal</Text>
          </TouchableOpacity>
        </View>
      </View>

      {deals.isLoading ? (
        <View style={{ flex: 1, justifyContent: "center", alignItems: "center" }}>
          <ActivityIndicator color={colors.brandPrimary} />
        </View>
      ) : (
        <ScrollView
          horizontal
          showsHorizontalScrollIndicator={false}
          style={{ marginTop: spacing.lg, flex: 1 }}
          contentContainerStyle={{
            paddingHorizontal: spacing.lg,
            gap: spacing.md,
            paddingBottom: 120,
          }}
        >
          {COLUMNS.map((col) => (
            <KanbanColumn
              key={col.id}
              col={col}
              deals={grouped[col.status] ?? []}
              onMove={requestMove}
              onQuickSet={(deal, status) => {
                if (!deal.custom) {
                  Alert.alert(
                    "Não é possível mover",
                    "Este é um briefing modelo. Anexe uma faixa primeiro.",
                  );
                  return;
                }
                move.mutate({ id: deal.id, status });
              }}
            />
          ))}
        </ScrollView>
      )}
    </View>
  );
}

function KanbanColumn({
  col,
  deals,
  onMove,
  onQuickSet,
}: {
  col: { id: string; label: string; status: string; short: string };
  deals: Deal[];
  onMove: (d: Deal) => void;
  onQuickSet: (d: Deal, status: string) => void;
}) {
  const { colors } = useTheme();
  const router = useRouter();

  return (
    <View
      style={[
        styles.col,
        { backgroundColor: colors.surfaceSecondary, borderColor: colors.border },
      ]}
    >
      <View style={styles.colHeader}>
        <View style={[styles.colDot, { backgroundColor: colors.brandPrimary }]} />
        <Text style={[styles.colLabel, { color: colors.onSurface }]}>{col.label}</Text>
        <View style={[styles.colBadge, { backgroundColor: colors.surfaceTertiary }]}>
          <Text style={[styles.colBadgeTxt, { color: colors.onSurfaceTertiary }]}>
            {deals.length}
          </Text>
        </View>
      </View>

      <ScrollView
        style={{ flex: 1 }}
        contentContainerStyle={{ gap: spacing.md, paddingBottom: spacing.xxl }}
        showsVerticalScrollIndicator={false}
      >
        {deals.length === 0 ? (
          <Text style={[styles.empty, { color: colors.muted }]}>Nenhum deal aqui ainda.</Text>
        ) : (
          deals.map((item) => {
            const days = daysUntil(item.deadline);
            const urgent = days !== null && days <= 7 && item.status !== "fechado";
            return (
              <View
                key={item.id}
                testID={`kanban-card-${item.id}`}
                style={[
                  styles.card,
                  {
                    backgroundColor: colors.surface,
                    borderColor: urgent ? colors.brandPrimary : colors.border,
                    borderWidth: urgent ? 1 : StyleSheet.hairlineWidth,
                  },
                ]}
              >
                <TouchableOpacity
                  onPress={() => router.push(`/deal/${item.id}`)}
                  activeOpacity={0.85}
                >
                  <Text style={[styles.client, { color: colors.muted }]} numberOfLines={1}>
                    {item.client.toUpperCase()}
                  </Text>
                  <Text style={[styles.project, { color: colors.onSurface }]} numberOfLines={2}>
                    {item.project}
                  </Text>
                  <View style={styles.cardMeta}>
                    <Text style={[styles.budget, { color: colors.brandPrimary }]}>
                      {formatBRL(item.budget_brl)}
                    </Text>
                    <Text style={[styles.tracks, { color: colors.muted }]}>
                      {item.matched_tracks.length} faixa(s)
                    </Text>
                  </View>
                  {item.deadline && (
                    <View style={styles.deadlineRow}>
                      <CalendarDays
                        color={urgent ? colors.brandPrimary : colors.muted}
                        size={11}
                        strokeWidth={2.2}
                      />
                      <Text
                        style={[
                          styles.deadlineTxt,
                          { color: urgent ? colors.brandPrimary : colors.muted },
                        ]}
                      >
                        {new Date(item.deadline + "T00:00:00").toLocaleDateString("pt-BR")}
                        {days !== null && days >= 0 && days <= 30 && ` · ${days}d`}
                        {days !== null && days < 0 && ` · atrasado`}
                      </Text>
                    </View>
                  )}
                </TouchableOpacity>

                {item.custom && (
                  <View style={styles.moveRow}>
                    <TouchableOpacity
                      testID={`kanban-move-${item.id}`}
                      onPress={() => onMove(item)}
                      activeOpacity={0.85}
                      style={[
                        styles.moveChip,
                        { backgroundColor: colors.brandPrimary },
                      ]}
                    >
                      <MoveRight color={colors.onBrandPrimary} size={11} strokeWidth={2.2} />
                      <Text style={[styles.moveChipTxt, { color: colors.onBrandPrimary }]}>
                        Mover
                      </Text>
                    </TouchableOpacity>
                    <View style={{ flexDirection: "row", gap: 4, flex: 1, flexWrap: "wrap", justifyContent: "flex-end" }}>
                      {COLUMNS.filter((c) => c.status !== item.status).map((c) => (
                        <TouchableOpacity
                          key={c.id}
                          testID={`kanban-set-${item.id}-${c.id}`}
                          onPress={() => onQuickSet(item, c.status)}
                          activeOpacity={0.85}
                          style={[
                            styles.quickChip,
                            { backgroundColor: colors.surfaceSecondary, borderColor: colors.border },
                          ]}
                        >
                          <Text
                            style={[styles.quickChipTxt, { color: colors.onSurfaceTertiary }]}
                            numberOfLines={1}
                          >
                            {c.short}
                          </Text>
                        </TouchableOpacity>
                      ))}
                    </View>
                  </View>
                )}
              </View>
            );
          })
        )}
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1 },

  headerRow: { flexDirection: "row", alignItems: "flex-start", gap: 10 },
  eyebrow: { fontSize: 10, fontWeight: "800", letterSpacing: 2, marginTop: spacing.md, marginBottom: 4 },
  title: { fontSize: 30, fontWeight: "700", letterSpacing: -0.8 },
  sub: { fontSize: 12, marginTop: 4, lineHeight: 18 },
  newBtn: {
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    paddingHorizontal: 14,
    paddingVertical: 10,
    borderRadius: 999,
    marginTop: spacing.lg,
  },
  newTxt: { fontSize: 12, fontWeight: "800", letterSpacing: 0.3 },

  col: {
    width: 300,
    borderRadius: radius.lg,
    borderWidth: StyleSheet.hairlineWidth,
    padding: spacing.md,
  },
  colHeader: {
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
    marginBottom: spacing.md,
  },
  colDot: { width: 8, height: 8, borderRadius: 4 },
  colLabel: { fontSize: 14, fontWeight: "800", letterSpacing: -0.2, flex: 1 },
  colBadge: { paddingHorizontal: 8, paddingVertical: 3, borderRadius: 999 },
  colBadgeTxt: { fontSize: 11, fontWeight: "800" },
  empty: { fontSize: 11, textAlign: "center", padding: spacing.lg, fontStyle: "italic" },

  card: {
    borderRadius: radius.md,
    padding: spacing.md,
  },
  client: { fontSize: 9, fontWeight: "800", letterSpacing: 1.2 },
  project: { fontSize: 14, fontWeight: "700", letterSpacing: -0.2, marginTop: 4, lineHeight: 18 },
  cardMeta: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    marginTop: 10,
  },
  budget: { fontSize: 14, fontWeight: "800" },
  tracks: { fontSize: 11 },
  deadlineRow: { flexDirection: "row", alignItems: "center", gap: 4, marginTop: 6 },
  deadlineTxt: { fontSize: 10, fontWeight: "700" },

  moveRow: {
    marginTop: 10,
    paddingTop: 10,
    borderTopWidth: StyleSheet.hairlineWidth,
    borderTopColor: "rgba(255,255,255,0.06)",
    flexDirection: "row",
    alignItems: "center",
    gap: 4,
    flexWrap: "wrap",
  },
  moveChip: {
    flexDirection: "row",
    alignItems: "center",
    gap: 4,
    paddingHorizontal: 10,
    paddingVertical: 5,
    borderRadius: 999,
  },
  moveChipTxt: { fontSize: 10, fontWeight: "800", letterSpacing: 0.3 },
  quickChip: {
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: 999,
    borderWidth: StyleSheet.hairlineWidth,
  },
  quickChipTxt: { fontSize: 10, fontWeight: "700", letterSpacing: 0.2 },
});
