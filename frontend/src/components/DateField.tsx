import { useState } from "react";
import { View, Text, StyleSheet, TouchableOpacity, Modal, Platform, Pressable } from "react-native";
import DateTimePicker, { DateType, useDefaultStyles } from "react-native-ui-datepicker";
import { CalendarDays, X } from "lucide-react-native";
import * as Haptics from "expo-haptics";

import { useTheme, spacing, radius } from "@/src/theme";

type Props = {
  value?: string | null; // YYYY-MM-DD
  onChange: (iso: string | null) => void;
  placeholder?: string;
  testID?: string;
};

/**
 * Field tipo "Deadline" com calendário flutuante. Toque abre um modal.
 * Botão "Limpar" apaga a data.
 */
export function DateField({ value, onChange, placeholder = "AAAA-MM-DD", testID }: Props) {
  const { colors } = useTheme();
  const defaults = useDefaultStyles();
  const [open, setOpen] = useState(false);

  const current: Date | undefined = value ? new Date(value + "T00:00:00") : undefined;
  const display = value
    ? new Date(value + "T00:00:00").toLocaleDateString("pt-BR")
    : "";

  function commit(date: DateType) {
    if (!date) return;
    const d = new Date(date as any);
    if (Number.isNaN(d.getTime())) return;
    const iso = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(
      d.getDate(),
    ).padStart(2, "0")}`;
    onChange(iso);
    if (Platform.OS !== "web") Haptics.selectionAsync();
  }

  return (
    <>
      <TouchableOpacity
        testID={testID}
        activeOpacity={0.85}
        onPress={() => setOpen(true)}
        style={[
          styles.field,
          { backgroundColor: colors.surfaceSecondary, borderColor: colors.border },
        ]}
      >
        <CalendarDays color={colors.muted} size={16} strokeWidth={2} />
        <Text
          style={[
            styles.fieldTxt,
            { color: value ? colors.onSurface : colors.muted, flex: 1 },
          ]}
        >
          {display || placeholder}
        </Text>
        {value ? (
          <TouchableOpacity
            onPress={() => onChange(null)}
            hitSlop={{ top: 10, bottom: 10, left: 10, right: 10 }}
            activeOpacity={0.6}
          >
            <X color={colors.muted} size={16} strokeWidth={2} />
          </TouchableOpacity>
        ) : null}
      </TouchableOpacity>

      <Modal visible={open} transparent animationType="fade" onRequestClose={() => setOpen(false)}>
        <Pressable
          onPress={() => setOpen(false)}
          style={styles.backdrop}
        >
          <Pressable
            onPress={() => {}}
            style={[
              styles.sheet,
              { backgroundColor: colors.surfaceSecondary, borderColor: colors.border },
            ]}
          >
            <View style={styles.sheetHeader}>
              <Text style={[styles.sheetTitle, { color: colors.onSurface }]}>
                Deadline de entrega
              </Text>
              <TouchableOpacity
                onPress={() => setOpen(false)}
                activeOpacity={0.7}
                hitSlop={{ top: 10, bottom: 10, left: 10, right: 10 }}
              >
                <X color={colors.muted} size={20} strokeWidth={2} />
              </TouchableOpacity>
            </View>
            <DateTimePicker
              mode="single"
              date={current}
              onChange={({ date }) => commit(date)}
              locale="pt-BR"
              firstDayOfWeek={0}
              styles={{
                ...defaults,
                today: { borderColor: colors.brandPrimary, borderWidth: 1 },
                today_label: { color: colors.brandPrimary },
                selected: { backgroundColor: colors.brandPrimary },
                selected_label: { color: colors.onBrandPrimary },
                day_label: { color: colors.onSurface },
                outside_label: { color: colors.muted },
                weekday_label: { color: colors.muted },
                month_selector_label: { color: colors.onSurface },
                year_selector_label: { color: colors.onSurface },
                header: { backgroundColor: "transparent" },
                button_next_image: { tintColor: colors.onSurface },
                button_prev_image: { tintColor: colors.onSurface },
              }}
            />
            <View style={styles.actions}>
              <TouchableOpacity
                onPress={() => {
                  onChange(null);
                  setOpen(false);
                }}
                activeOpacity={0.85}
                style={[styles.actBtn, { backgroundColor: colors.surfaceTertiary }]}
              >
                <Text style={{ color: colors.muted, fontWeight: "700", fontSize: 13 }}>
                  Limpar
                </Text>
              </TouchableOpacity>
              <TouchableOpacity
                onPress={() => setOpen(false)}
                activeOpacity={0.88}
                style={[styles.actBtn, { backgroundColor: colors.brandPrimary, flex: 1 }]}
              >
                <Text
                  style={{ color: colors.onBrandPrimary, fontWeight: "800", fontSize: 13 }}
                >
                  OK
                </Text>
              </TouchableOpacity>
            </View>
          </Pressable>
        </Pressable>
      </Modal>
    </>
  );
}

const styles = StyleSheet.create({
  field: {
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
    paddingHorizontal: spacing.md,
    paddingVertical: 14,
    borderRadius: radius.md,
    borderWidth: StyleSheet.hairlineWidth,
  },
  fieldTxt: { fontSize: 15, fontWeight: "600" },

  backdrop: {
    flex: 1,
    backgroundColor: "rgba(0,0,0,0.55)",
    justifyContent: "center",
    alignItems: "center",
    padding: 20,
  },
  sheet: {
    width: "100%",
    maxWidth: 420,
    borderRadius: radius.lg,
    borderWidth: StyleSheet.hairlineWidth,
    padding: spacing.lg,
  },
  sheetHeader: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    marginBottom: spacing.md,
  },
  sheetTitle: { fontSize: 15, fontWeight: "800", letterSpacing: -0.2 },
  actions: {
    marginTop: spacing.md,
    flexDirection: "row",
    gap: spacing.sm,
  },
  actBtn: {
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderRadius: 999,
    alignItems: "center",
    justifyContent: "center",
  },
});
