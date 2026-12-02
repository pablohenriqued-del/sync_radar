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
import { useState, useMemo } from "react";
import { Plus, CalendarDays, Clock, MoveHorizontal } from "lucide-react-native";
import * as Haptics from "expo-haptics";
import DraggableFlatList, {
  RenderItemParams,
  ScaleDecorator,
} from "react-native-draggable-flatlist";

import { api, Deal } from "@/src/api";
import { useTheme, spacing, radius } from "@/src/theme";

const COLUMNS: { id: string; label: string; status: string }[] = [
  { id: "urgente", label: "Urgentes", status: "urgente" },
  { id: "em-negociação", label: "Em negociação", status: "em-negociação" },
  { id: "shortlist", label: "Shortlist", status: "shortlist" },
  { id: "fechado", label: "Fechados", status: "fechado" },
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
    const now = Date.now();
    const days = Math.ceil((d - now) / 86_400_000);
    return days;
  } catch {
    return null;
  }
}

export default function DealsKanban() {
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  const router = useRouter();

  const deals = useQuery({ queryKey: ["deals"], queryFn: api.deals });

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

  return (
    <View style={[styles.root, { backgroundColor: colors.surface }]} testID="deals-kanban">
      <View style={{ paddingTop: insets.top, paddingHorizontal: spacing.lg }}>
        <View style={styles.headerRow}>
          <View style={{ flex: 1 }}>
            <Text style={[styles.eyebrow, { color: colors.brandPrimary }]}>DEAL PIPELINE</Text>
            <Text style={[styles.title, { color: colors.onSurface }]}>Kanban</Text>
            <Text style={[styles.sub, { color: colors.muted }]}>
              Arraste para reordenar na coluna · toque “Mover” para mudar de etapa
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
          contentContainerStyle={{ paddingHorizontal: spacing.lg, gap: spacing.md, paddingBottom: 120 }}
        >
          {COLUMNS.map((col) => (
            <KanbanColumn
              key={col.id}
              col={col}
              deals={grouped[col.status] ?? []}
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
}: {
  col: { id: string; label: string; status: string };
  deals: Deal[];
}) {
  const { colors } = useTheme();
  const router = useRouter();
  const qc = useQueryClient();
  const [items, setItems] = useState(deals);

  // Keep local ordering in sync when server data changes
  useMemo(() => {
    setItems(deals);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [deals.map((d) => d.id).join("|")]);

  const moveMut = useMutation({
    mutationFn: ({ deal_id, status }: { deal_id: string; status: string }) =>
      api.updateDeal(deal_id, { status }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["deals"] });
    },
  });

  function moveTo(deal: Deal, newStatus: string) {
    if (!deal.custom) {
      Alert.alert(
        "Não é possível mover",
        "Este é um briefing modelo. Anexe uma faixa primeiro para transformar em deal editável.",
      );
      return;
    }
    if (Platform.OS !== "web") Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Medium);
    moveMut.mutate({ deal_id: deal.id, status: newStatus });
  }

  function showMoveMenu(deal: Deal) {
    const others = COLUMNS.filter((c) => c.status !== deal.status);
    if (Platform.OS === "web") {
      const label = prompt(
        `Mover "${deal.project}" para qual etapa?\n${others.map((c, i) => `${i + 1}. ${c.label}`).join("\n")}`,
        "1",
      );
      const idx = parseInt(label ?? "", 10) - 1;
      if (!Number.isNaN(idx) && others[idx]) moveTo(deal, others[idx].status);
      return;
    }
    Alert.alert(
      "Mover deal",
      `Para onde levar "${deal.project}"?`,
      [
        ...others.map((c) => ({
          text: c.label,
          onPress: () => moveTo(deal, c.status),
        })),
        { text: "Cancelar", style: "cancel" as const },
      ],
    );
  }

  const renderItem = ({ item, drag, isActive }: RenderItemParams<Deal>) => {
    const days = daysUntil(item.deadline);
    const urgent = days !== null && days <= 7 && item.status !== "fechado";
    return (
      <ScaleDecorator>
        <TouchableOpacity
          testID={`kanban-card-${item.id}`}
          onLongPress={drag}
          onPress={() => router.push(`/deal/${item.id}`)}
          activeOpacity={0.9}
          style={[
            styles.card,
            {
              backgroundColor: isActive ? colors.surfaceTertiary : colors.surfaceSecondary,
              borderColor: urgent ? colors.brandPrimary : colors.border,
              borderWidth: urgent ? 1 : StyleSheet.hairlineWidth,
            },
          ]}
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
              <CalendarDays color={urgent ? colors.brandPrimary : colors.muted} size={11} strokeWidth={2.2} />
              <Text style={[styles.deadlineTxt, { color: urgent ? colors.brandPrimary : colors.muted }]}>
                {new Date(item.deadline + "T00:00:00").toLocaleDateString("pt-BR")}
                {days !== null && days >= 0 && days <= 30 && ` · ${days}d`}
                {days !== null && days < 0 && ` · atrasado`}
              </Text>
            </View>
          )}
          {item.custom && (
            <TouchableOpacity
              testID={`kanban-move-${item.id}`}
              onPress={(e) => {
                e.stopPropagation();
                showMoveMenu(item);
              }}
              activeOpacity={0.85}
              style={[styles.moveChip, { backgroundColor: colors.surfaceTertiary, borderColor: colors.border }]}
            >
              <MoveHorizontal color={colors.onSurfaceTertiary} size={11} strokeWidth={2.2} />
              <Text style={[styles.moveChipTxt, { color: colors.onSurfaceTertiary }]}>Mover</Text>
            </TouchableOpacity>
          )}
        </TouchableOpacity>
      </ScaleDecorator>
    );
  };

  return (
    <View style={[styles.col, { backgroundColor: colors.surfaceSecondary, borderColor: colors.border }]}>
      <View style={styles.colHeader}>
        <Text style={[styles.colLabel, { color: colors.onSurface }]}>{col.label}</Text>
        <View style={[styles.colBadge, { backgroundColor: colors.surfaceTertiary }]}>
          <Text style={[styles.colBadgeTxt, { color: colors.onSurfaceTertiary }]}>{items.length}</Text>
        </View>
      </View>
      {items.length === 0 ? (
        <Text style={[styles.empty, { color: colors.muted }]}>Nenhum deal aqui ainda.</Text>
      ) : (
        <DraggableFlatList
          data={items}
          keyExtractor={(d) => d.id}
          renderItem={renderItem}
          onDragEnd={({ data }) => setItems(data)}
          activationDistance={12}
          contentContainerStyle={{ gap: spacing.md, paddingBottom: spacing.lg }}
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

  col: {
    width: 280,
    borderRadius: radius.lg,
    borderWidth: StyleSheet.hairlineWidth,
    padding: spacing.md,
  },
  colHeader: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    marginBottom: spacing.md,
  },
  colLabel: { fontSize: 14, fontWeight: "800", letterSpacing: -0.2 },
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
  moveChip: {
    flexDirection: "row",
    alignItems: "center",
    gap: 4,
    alignSelf: "flex-start",
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: 999,
    borderWidth: StyleSheet.hairlineWidth,
    marginTop: 8,
  },
  moveChipTxt: { fontSize: 10, fontWeight: "800", letterSpacing: 0.3 },
});
