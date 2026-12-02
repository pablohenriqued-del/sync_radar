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
import { useMemo } from "react";
import { Plus, CalendarDays, MoveRight, GripVertical } from "lucide-react-native";
import * as Haptics from "expo-haptics";
import DraggableFlatList, {
  RenderItemParams,
  ScaleDecorator,
} from "react-native-draggable-flatlist";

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

  const reorder = useMutation({
    mutationFn: ({ status, ordered_ids }: { status: string; ordered_ids: string[] }) =>
      api.reorderColumn(status, ordered_ids),
    onError: () => {
      Alert.alert("Não foi possível salvar a ordem", "Tente novamente.");
    },
    onSettled: () => qc.invalidateQueries({ queryKey: ["deals"] }),
  });

  const commitDrag = (status: string, nextOrder: Deal[]) => {
    // Optimistic — já aplica a ordem no cache
    const prev = qc.getQueryData<Deal[]>(["deals"]);
    if (prev) {
      const customIds = nextOrder.filter((d) => d.custom).map((d) => d.id);
      qc.setQueryData<Deal[]>(
        ["deals"],
        prev.map((d) => {
          if (d.status !== status || !d.custom) return d;
          const newIdx = customIds.indexOf(d.id);
          return newIdx >= 0 ? { ...d, sort_index: newIdx } : d;
        }),
      );
    }
    const customIds = nextOrder.filter((d) => d.custom).map((d) => d.id);
    if (customIds.length > 0) {
      reorder.mutate({ status, ordered_ids: customIds });
    }
  };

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
    // Ordena cada coluna: custom por sort_index asc, não-custom (modelo) no fim
    for (const k of Object.keys(out)) {
      out[k].sort((a, b) => {
        if (a.custom && !b.custom) return -1;
        if (!a.custom && b.custom) return 1;
        return (a.sort_index ?? 0) - (b.sort_index ?? 0);
      });
    }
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
              Toque “Mover” para mudar de etapa. Segure o botão ⋮ e arraste para reordenar dentro da coluna — a ordem fica salva.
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
              onDragEnd={(nextOrder) => commitDrag(col.status, nextOrder)}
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
  onDragEnd,
}: {
  col: { id: string; label: string; status: string; short: string };
  deals: Deal[];
  onMove: (d: Deal) => void;
  onDragEnd: (nextOrder: Deal[]) => void;
}) {
  const { colors } = useTheme();
  const router = useRouter();

  const renderItem = ({ item, drag, isActive }: RenderItemParams<Deal>) => {
    const days = daysUntil(item.deadline);
    const urgent = days !== null && days <= 7 && item.status !== "fechado";
    return (
      <ScaleDecorator>
        <View
          testID={`kanban-card-${item.id}`}
          style={[
            styles.card,
            {
              backgroundColor: colors.surface,
              borderColor: urgent ? colors.brandPrimary : colors.border,
              borderWidth: urgent ? 1 : StyleSheet.hairlineWidth,
              marginBottom: spacing.md,
              shadowOpacity: isActive ? 0.3 : 0,
              shadowRadius: 8,
              shadowColor: "#000",
            },
          ]}
        >
          <View style={{ flexDirection: "row", alignItems: "flex-start" }}>
            <TouchableOpacity
              onPress={() => router.push(`/deal/${item.id}`)}
              activeOpacity={0.85}
              style={{ flex: 1 }}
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
              <TouchableOpacity
                testID={`kanban-drag-${item.id}`}
                onLongPress={() => {
                  if (Platform.OS !== "web") {
                    Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Medium);
                  }
                  drag();
                }}
                delayLongPress={120}
                style={styles.dragHandle}
                activeOpacity={0.6}
                hitSlop={{ top: 8, bottom: 8, left: 8, right: 8 }}
              >
                <GripVertical
                  color={colors.onSurfaceTertiary}
                  size={18}
                  strokeWidth={2}
                />
              </TouchableOpacity>
            )}
          </View>

          {item.custom ? (
            <TouchableOpacity
              testID={`kanban-move-${item.id}`}
              onPress={() => onMove(item)}
              activeOpacity={0.85}
              style={[
                styles.moveBtn,
                { backgroundColor: colors.brandPrimary },
              ]}
            >
              <MoveRight color={colors.onBrandPrimary} size={14} strokeWidth={2.4} />
              <Text style={[styles.moveBtnTxt, { color: colors.onBrandPrimary }]}>
                Mover para outra etapa
              </Text>
            </TouchableOpacity>
          ) : (
            <View style={[styles.lockedTag, { borderColor: colors.border }]}>
              <Text style={[styles.lockedTxt, { color: colors.muted }]}>
                Briefing modelo · anexe uma faixa para mover
              </Text>
            </View>
          )}
        </View>
      </ScaleDecorator>
    );
  };

  return (
    <View
      style={[
        styles.column,
        { backgroundColor: colors.surfaceSecondary, borderColor: colors.border },
      ]}
    >
      <View style={styles.colHeader}>
        <View style={{ flex: 1 }}>
          <Text style={[styles.colTitle, { color: colors.onSurface }]}>{col.label}</Text>
          <Text style={[styles.colSub, { color: colors.muted }]}>{col.short}</Text>
        </View>
        <View style={[styles.colBadge, { backgroundColor: colors.surface }]}>
          <Text style={[styles.colBadgeTxt, { color: colors.onSurfaceTertiary }]}>
            {deals.length}
          </Text>
        </View>
      </View>

      {deals.length === 0 ? (
        <Text style={[styles.empty, { color: colors.muted }]}>Nenhum deal aqui ainda.</Text>
      ) : (
        <DraggableFlatList<Deal>
          data={deals}
          keyExtractor={(d) => d.id}
          renderItem={renderItem}
          onDragEnd={({ data }) => onDragEnd(data)}
          activationDistance={8}
          autoscrollThreshold={60}
          contentContainerStyle={{ paddingBottom: spacing.xxl }}
          showsVerticalScrollIndicator={false}
        />
      )}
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

  column: {
    width: 300,
    borderRadius: radius.lg,
    borderWidth: StyleSheet.hairlineWidth,
    padding: spacing.md,
  },
  colHeader: {
    flexDirection: "row",
    alignItems: "flex-start",
    gap: 8,
    marginBottom: spacing.md,
  },
  colTitle: { fontSize: 14, fontWeight: "800", letterSpacing: -0.2 },
  colSub: { fontSize: 10, marginTop: 2, letterSpacing: 0.3, fontWeight: "600" },
  colBadge: { paddingHorizontal: 10, paddingVertical: 4, borderRadius: 999, alignSelf: "flex-start" },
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

  dragHandle: {
    marginLeft: 8,
    paddingHorizontal: 4,
    paddingVertical: 8,
    alignItems: "center",
    justifyContent: "center",
  },

  moveBtn: {
    marginTop: 12,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 6,
    paddingVertical: 10,
    borderRadius: radius.sm,
  },
  moveBtnTxt: { fontSize: 12, fontWeight: "800", letterSpacing: 0.3 },
  lockedTag: {
    marginTop: 12,
    paddingVertical: 8,
    paddingHorizontal: 10,
    borderRadius: radius.sm,
    borderWidth: StyleSheet.hairlineWidth,
    borderStyle: "dashed",
  },
  lockedTxt: { fontSize: 10, textAlign: "center", fontWeight: "600" },
});
