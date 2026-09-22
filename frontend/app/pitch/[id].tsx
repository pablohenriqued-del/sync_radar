import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  TextInput,
  ActivityIndicator,
  Platform,
  Share,
} from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { useQuery } from "@tanstack/react-query";
import { useLocalSearchParams, useRouter } from "expo-router";
import { useState } from "react";
import * as Clipboard from "expo-clipboard";
import * as Haptics from "expo-haptics";
import { ChevronLeft, Sparkles, Copy, Check, Send } from "lucide-react-native";

import { api } from "@/src/api";
import { useTheme, spacing, radius } from "@/src/theme";

export default function PitchScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  const router = useRouter();

  const track = useQuery({ queryKey: ["track", id], queryFn: () => api.track(id!) });

  const [agency, setAgency] = useState("Wieden+Kennedy");
  const [campaign, setCampaign] = useState("New Fall Campaign — 30s spot");
  const [contactFirstName, setContactFirstName] = useState("");
  const [loading, setLoading] = useState(false);
  const [subject, setSubject] = useState<string | null>(null);
  const [body, setBody] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  async function generate() {
    if (!id) return;
    if (Platform.OS !== "web") Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Heavy);
    setLoading(true);
    setSubject(null);
    setBody(null);
    try {
      const res = await api.pitchEmail({
        track_id: id,
        agency,
        campaign,
        contact_first_name: contactFirstName || undefined,
      });
      setSubject(res.subject);
      setBody(res.body);
    } catch {
      setSubject("Draft failed");
      setBody("Something went wrong — please try again.");
    } finally {
      setLoading(false);
    }
  }

  async function copyAll() {
    if (!subject || !body) return;
    const combined = `${subject}\n\n${body}`;
    await Clipboard.setStringAsync(combined);
    if (Platform.OS !== "web") Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  }

  async function share() {
    if (!subject || !body) return;
    try {
      await Share.share({ title: subject, message: `${subject}\n\n${body}` });
    } catch {}
  }

  const t = track.data;

  return (
    <View style={[styles.root, { backgroundColor: colors.surface }]} testID="pitch-screen">
      <View style={[styles.header, { paddingTop: insets.top + 8 }]}>
        <TouchableOpacity
          testID="pitch-back"
          onPress={() => router.back()}
          activeOpacity={0.85}
          style={[styles.backBtn, { backgroundColor: colors.surfaceSecondary }]}
        >
          <ChevronLeft color={colors.onSurface} size={22} strokeWidth={2} />
        </TouchableOpacity>
        <View style={{ flex: 1 }}>
          <Text style={[styles.eyebrow, { color: colors.brandPrimary }]}>PITCH WRITER · AI</Text>
          <Text style={[styles.title, { color: colors.onSurface }]} numberOfLines={1}>
            {t?.title ?? "…"}
          </Text>
        </View>
      </View>

      <ScrollView
        contentContainerStyle={{ padding: spacing.lg, paddingBottom: 160 }}
        keyboardShouldPersistTaps="handled"
        showsVerticalScrollIndicator={false}
      >
        <Text style={[styles.sub, { color: colors.muted }]}>
          Draft a tasteful email pitching this track to an agency. Claude reasons over the track&apos;s
          rights, mood and brand fit.
        </Text>

        <FieldLabel label="Agency" />
        <TextInput
          testID="pitch-agency"
          value={agency}
          onChangeText={setAgency}
          placeholder="e.g. Wieden+Kennedy Tokyo"
          placeholderTextColor={colors.muted}
          style={[
            styles.input,
            { color: colors.onSurface, backgroundColor: colors.surfaceSecondary, borderColor: colors.border },
          ]}
        />

        <FieldLabel label="Campaign" />
        <TextInput
          testID="pitch-campaign"
          value={campaign}
          onChangeText={setCampaign}
          placeholder="e.g. Nissan — Neon City Nights, 60s hero cut"
          placeholderTextColor={colors.muted}
          multiline
          style={[
            styles.input,
            styles.multiline,
            { color: colors.onSurface, backgroundColor: colors.surfaceSecondary, borderColor: colors.border },
          ]}
        />

        <FieldLabel label="Contact first name  · optional" />
        <TextInput
          testID="pitch-contact"
          value={contactFirstName}
          onChangeText={setContactFirstName}
          placeholder="e.g. Aya"
          placeholderTextColor={colors.muted}
          style={[
            styles.input,
            { color: colors.onSurface, backgroundColor: colors.surfaceSecondary, borderColor: colors.border },
          ]}
        />

        <TouchableOpacity
          testID="pitch-generate"
          onPress={generate}
          disabled={loading}
          activeOpacity={0.88}
          style={[styles.generateBtn, { backgroundColor: colors.brandPrimary }]}
        >
          {loading ? (
            <ActivityIndicator color={colors.onBrandPrimary} />
          ) : (
            <>
              <Sparkles color={colors.onBrandPrimary} size={16} strokeWidth={2.2} />
              <Text style={[styles.generateTxt, { color: colors.onBrandPrimary }]}>
                {subject ? "Regenerate" : "Generate pitch email"}
              </Text>
            </>
          )}
        </TouchableOpacity>

        {subject && body && (
          <View
            style={[
              styles.emailCard,
              { backgroundColor: colors.surfaceSecondary, borderColor: colors.border },
            ]}
          >
            <View style={styles.emailHeader}>
              <Text style={[styles.emailLbl, { color: colors.muted }]}>SUBJECT</Text>
              <Text style={[styles.emailSubject, { color: colors.onSurface }]}>{subject}</Text>
            </View>
            <View style={[styles.dividerLine, { backgroundColor: colors.border }]} />
            <View style={styles.emailBody}>
              <Text style={[styles.emailBodyTxt, { color: colors.onSurfaceSecondary }]}>
                {body}
              </Text>
            </View>

            <View style={styles.actions}>
              <TouchableOpacity
                testID="pitch-copy"
                onPress={copyAll}
                activeOpacity={0.85}
                style={[
                  styles.actionBtn,
                  { backgroundColor: colors.surfaceTertiary, borderColor: colors.border },
                ]}
              >
                {copied ? (
                  <Check color={colors.success} size={16} strokeWidth={2.2} />
                ) : (
                  <Copy color={colors.onSurface} size={16} strokeWidth={2} />
                )}
                <Text style={[styles.actionTxt, { color: copied ? colors.success : colors.onSurface }]}>
                  {copied ? "Copied" : "Copy"}
                </Text>
              </TouchableOpacity>
              <TouchableOpacity
                testID="pitch-share"
                onPress={share}
                activeOpacity={0.85}
                style={[styles.actionBtn, { backgroundColor: colors.brandPrimary, borderColor: colors.brandPrimary }]}
              >
                <Send color={colors.onBrandPrimary} size={16} strokeWidth={2.2} />
                <Text style={[styles.actionTxt, { color: colors.onBrandPrimary }]}>Share</Text>
              </TouchableOpacity>
            </View>
          </View>
        )}
      </ScrollView>
    </View>
  );
}

function FieldLabel({ label }: { label: string }) {
  const { colors } = useTheme();
  return (
    <Text style={[styles.fieldLbl, { color: colors.muted }]}>{label.toUpperCase()}</Text>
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
  sub: { fontSize: 13, lineHeight: 19 },

  fieldLbl: {
    fontSize: 10,
    fontWeight: "800",
    letterSpacing: 1.6,
    marginTop: spacing.xl,
    marginBottom: 6,
  },
  input: {
    borderWidth: StyleSheet.hairlineWidth,
    borderRadius: radius.md,
    padding: spacing.md,
    fontSize: 15,
  },
  multiline: {
    minHeight: 72,
    textAlignVertical: "top",
  },

  generateBtn: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 8,
    paddingVertical: 14,
    borderRadius: radius.pill,
    marginTop: spacing.xxl,
  },
  generateTxt: { fontSize: 14, fontWeight: "700", letterSpacing: 0.3 },

  emailCard: {
    marginTop: spacing.xl,
    borderRadius: radius.lg,
    borderWidth: StyleSheet.hairlineWidth,
    overflow: "hidden",
  },
  emailHeader: { padding: spacing.lg },
  emailLbl: { fontSize: 9, fontWeight: "800", letterSpacing: 1.6, marginBottom: 6 },
  emailSubject: { fontSize: 17, fontWeight: "700", letterSpacing: -0.3, lineHeight: 22 },
  dividerLine: { height: StyleSheet.hairlineWidth },
  emailBody: { padding: spacing.lg, paddingTop: spacing.lg },
  emailBodyTxt: { fontSize: 14, lineHeight: 22 },
  actions: {
    flexDirection: "row",
    padding: spacing.md,
    gap: spacing.sm,
    borderTopWidth: StyleSheet.hairlineWidth,
    borderTopColor: "rgba(255,255,255,0.06)",
  },
  actionBtn: {
    flex: 1,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 6,
    paddingVertical: 12,
    borderRadius: radius.pill,
    borderWidth: 1,
  },
  actionTxt: { fontSize: 13, fontWeight: "700", letterSpacing: 0.3 },
});
