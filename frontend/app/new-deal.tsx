import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  TextInput,
  ActivityIndicator,
  Platform,
} from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useLocalSearchParams, useRouter } from "expo-router";
import { ChevronLeft } from "lucide-react-native";
import { useState } from "react";
import * as Haptics from "expo-haptics";
import { KeyboardAwareScrollView } from "react-native-keyboard-controller";

import { api } from "@/src/api";
import { useTheme, spacing, radius } from "@/src/theme";

const TERRITORIES = ["Brasil", "Brasil + Lusofonia", "LATAM", "Mundial"];
const MEDIAS = [
  "TV + Digital",
  "TV aberta",
  "Digital",
  "Redes Sociais",
  "Cinema",
  "Streaming",
  "OOH",
  "Game",
];
const EXCLUSIVITIES = [
  { id: "não-exclusivo", label: "Não-exclusivo" },
  { id: "exclusivo-categoria", label: "Exclusivo por categoria" },
  { id: "totalmente-exclusivo", label: "Totalmente exclusivo" },
];
const DURATIONS = [
  { m: 3, label: "3 meses" },
  { m: 6, label: "6 meses" },
  { m: 12, label: "1 ano" },
  { m: 24, label: "2 anos" },
  { m: 60, label: "5 anos" },
];

export default function NewDeal() {
  const { trackId } = useLocalSearchParams<{ trackId?: string }>();
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  const router = useRouter();
  const qc = useQueryClient();

  const [client, setClient] = useState("");
  const [project, setProject] = useState("");
  const [brief, setBrief] = useState("");
  const [budget, setBudget] = useState("");
  const [deadline, setDeadline] = useState("");
  const [territory, setTerritory] = useState("Brasil");
  const [media, setMedia] = useState("TV + Digital");
  const [duration, setDuration] = useState(6);
  const [exclusivity, setExclusivity] = useState<string>("não-exclusivo");

  const create = useMutation({
    mutationFn: async () => {
      const deal = await api.createDeal({
        client: client.trim(),
        project: project.trim(),
        brief: brief.trim(),
        budget_brl: parseInt(budget.replace(/\D/g, ""), 10) || 0,
        territory,
        media,
        duration_months: duration,
        exclusivity,
        status: "em-negociação",
        deadline: deadline.trim() || null,
      });
      if (trackId) {
        await api.addTrackToDeal(deal.id, trackId);
      }
      return deal;
    },
    onSuccess: (deal) => {
      qc.invalidateQueries({ queryKey: ["deals"] });
      if (Platform.OS !== "web")
        Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
      router.replace(`/deal/${deal.id}`);
    },
  });

  const canSave = client.trim().length > 0 && project.trim().length > 0;

  return (
    <View style={[styles.root, { backgroundColor: colors.surface }]} testID="new-deal-screen">
      <View style={[styles.header, { paddingTop: insets.top + 8 }]}>
        <TouchableOpacity
          onPress={() => router.back()}
          activeOpacity={0.85}
          style={[styles.backBtn, { backgroundColor: colors.surfaceSecondary }]}
        >
          <ChevronLeft color={colors.onSurface} size={22} strokeWidth={2} />
        </TouchableOpacity>
        <View style={{ flex: 1 }}>
          <Text style={[styles.eyebrow, { color: colors.brandPrimary }]}>NOVO DEAL</Text>
          <Text style={[styles.title, { color: colors.onSurface }]}>Criar no pipeline</Text>
        </View>
      </View>

      <KeyboardAwareScrollView
        bottomOffset={120}
        contentContainerStyle={{ padding: spacing.lg, paddingBottom: 140 }}
        showsVerticalScrollIndicator={false}
        keyboardShouldPersistTaps="handled"
      >
        <Field label="Cliente / Agência *">
          <TextInput
            testID="new-deal-client"
            value={client}
            onChangeText={setClient}
            placeholder="ex: AlmapBBDO · Ogilvy · Suno United"
            placeholderTextColor={colors.muted}
            style={[
              styles.input,
              { color: colors.onSurface, backgroundColor: colors.surfaceSecondary, borderColor: colors.border },
            ]}
          />
        </Field>

        <Field label="Projeto / Campanha *">
          <TextInput
            testID="new-deal-project"
            value={project}
            onChangeText={setProject}
            placeholder="ex: Natura — Dia das Mães"
            placeholderTextColor={colors.muted}
            style={[
              styles.input,
              { color: colors.onSurface, backgroundColor: colors.surfaceSecondary, borderColor: colors.border },
            ]}
          />
        </Field>

        <Field label="Briefing (texto livre)">
          <TextInput
            testID="new-deal-brief"
            value={brief}
            onChangeText={setBrief}
            placeholder="Descreva o clima, duração do corte, deadline…"
            placeholderTextColor={colors.muted}
            multiline
            style={[
              styles.input,
              styles.multi,
              { color: colors.onSurface, backgroundColor: colors.surfaceSecondary, borderColor: colors.border },
            ]}
          />
        </Field>

        <Field label="Budget indicado (R$)">
          <TextInput
            testID="new-deal-budget"
            value={budget}
            onChangeText={setBudget}
            placeholder="ex: 500000"
            keyboardType="numeric"
            placeholderTextColor={colors.muted}
            style={[
              styles.input,
              { color: colors.onSurface, backgroundColor: colors.surfaceSecondary, borderColor: colors.border },
            ]}
          />
        </Field>

        <Field label="Deadline de entrega (AAAA-MM-DD)">
          <TextInput
            testID="new-deal-deadline"
            value={deadline}
            onChangeText={setDeadline}
            placeholder="ex: 2027-03-15"
            placeholderTextColor={colors.muted}
            autoCapitalize="none"
            style={[
              styles.input,
              { color: colors.onSurface, backgroundColor: colors.surfaceSecondary, borderColor: colors.border },
            ]}
          />
        </Field>

        <Field label="Território">
          <ChipRow
            testPrefix="terr"
            items={TERRITORIES.map((t) => ({ id: t, label: t }))}
            selected={territory}
            onSelect={setTerritory}
          />
        </Field>

        <Field label="Mídia">
          <ChipRow
            testPrefix="med"
            items={MEDIAS.map((m) => ({ id: m, label: m }))}
            selected={media}
            onSelect={setMedia}
          />
        </Field>

        <Field label="Prazo">
          <ChipRow
            testPrefix="dur"
            items={DURATIONS.map((d) => ({ id: String(d.m), label: d.label }))}
            selected={String(duration)}
            onSelect={(v) => setDuration(parseInt(v, 10))}
          />
        </Field>

        <Field label="Exclusividade">
          <ChipRow
            testPrefix="excl"
            items={EXCLUSIVITIES}
            selected={exclusivity}
            onSelect={setExclusivity}
          />
        </Field>

        <TouchableOpacity
          testID="new-deal-save"
          disabled={!canSave || create.isPending}
          onPress={() => create.mutate()}
          activeOpacity={0.88}
          style={[
            styles.saveBtn,
            {
              backgroundColor: canSave ? colors.brandPrimary : colors.surfaceTertiary,
              opacity: create.isPending ? 0.7 : 1,
            },
          ]}
        >
          {create.isPending ? (
            <ActivityIndicator color={colors.onBrandPrimary} />
          ) : (
            <Text style={[styles.saveTxt, { color: canSave ? colors.onBrandPrimary : colors.muted }]}>
              {trackId ? "Criar deal e anexar faixa" : "Criar deal"}
            </Text>
          )}
        </TouchableOpacity>
      </KeyboardAwareScrollView>
    </View>
  );
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  const { colors } = useTheme();
  return (
    <View style={{ marginTop: spacing.xl }}>
      <Text style={[styles.fieldLbl, { color: colors.muted }]}>{label.toUpperCase()}</Text>
      {children}
    </View>
  );
}

function ChipRow({
  items,
  selected,
  onSelect,
  testPrefix,
}: {
  items: { id: string; label: string }[];
  selected: string;
  onSelect: (v: string) => void;
  testPrefix: string;
}) {
  const { colors } = useTheme();
  return (
    <ScrollView
      horizontal
      showsHorizontalScrollIndicator={false}
      contentContainerStyle={{ gap: 8, paddingRight: 16 }}
    >
      {items.map((o) => {
        const active = o.id === selected;
        return (
          <TouchableOpacity
            key={o.id}
            testID={`${testPrefix}-${o.id}`}
            onPress={() => {
              if (Platform.OS !== "web") Haptics.selectionAsync();
              onSelect(o.id);
            }}
            activeOpacity={0.85}
            style={{
              flexShrink: 0,
              height: 38,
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
                fontSize: 13,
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
  title: { fontSize: 22, fontWeight: "700", letterSpacing: -0.4 },

  fieldLbl: {
    fontSize: 10,
    fontWeight: "800",
    letterSpacing: 1.6,
    marginBottom: 6,
  },
  input: {
    borderWidth: StyleSheet.hairlineWidth,
    borderRadius: radius.md,
    padding: spacing.md,
    fontSize: 15,
  },
  multi: { minHeight: 90, textAlignVertical: "top" },

  saveBtn: {
    marginTop: spacing.xxl,
    paddingVertical: 16,
    borderRadius: radius.pill,
    alignItems: "center",
  },
  saveTxt: { fontSize: 15, fontWeight: "800", letterSpacing: 0.3 },
});
