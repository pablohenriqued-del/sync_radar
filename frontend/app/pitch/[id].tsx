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
  Linking,
} from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { useQuery } from "@tanstack/react-query";
import { useLocalSearchParams, useRouter } from "expo-router";
import { useState } from "react";
import * as Clipboard from "expo-clipboard";
import * as Haptics from "expo-haptics";
import Constants from "expo-constants";
import { ChevronLeft, Sparkles, Copy, Check, Send, FileText, Download } from "lucide-react-native";

import { api, PitchPackage } from "@/src/api";
import { useTheme, spacing, radius } from "@/src/theme";

const BACKEND = process.env.EXPO_PUBLIC_BACKEND_URL as string;

export default function PitchScreen() {
  const { id, dealId } = useLocalSearchParams<{ id: string; dealId?: string }>();
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  const router = useRouter();

  const track = useQuery({ queryKey: ["track", id], queryFn: () => api.track(id!) });
  const deal = useQuery({
    queryKey: ["deal", dealId],
    queryFn: () => api.deal(dealId!),
    enabled: !!dealId,
  });

  const [agency, setAgency] = useState(deal.data?.client || "");
  const [campaign, setCampaign] = useState(deal.data?.project || "");
  const [contactFirstName, setContactFirstName] = useState("");

  const [docsLoading, setDocsLoading] = useState(false);
  const [docs, setDocs] = useState<PitchPackage | null>(null);

  const [emailLoading, setEmailLoading] = useState(false);
  const [subject, setSubject] = useState<string | null>(null);
  const [body, setBody] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  async function generateDocs() {
    if (!id) return;
    if (Platform.OS !== "web") Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Medium);
    setDocsLoading(true);
    try {
      const res = await api.pitchPackage({ track_id: id, deal_id: dealId ?? null });
      setDocs(res);
    } finally {
      setDocsLoading(false);
    }
  }

  async function generateEmail() {
    if (!id) return;
    if (Platform.OS !== "web") Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Heavy);
    setEmailLoading(true);
    setSubject(null);
    setBody(null);
    try {
      const res = await api.pitchEmail({
        track_id: id,
        agency: agency || "a agência",
        campaign: campaign || "a campanha",
        contact_first_name: contactFirstName || undefined,
      });
      let finalBody = res.body;
      if (docs && docs.documents.length > 0) {
        const attLines = docs.documents.map((d) => `📎 ${d.title}`).join("\n");
        finalBody = `${finalBody}\n\nAnexos:\n${attLines}`;
      }
      setSubject(res.subject);
      setBody(finalBody);
    } catch {
      setSubject("Falha ao gerar o e-mail");
      setBody("Tente novamente em alguns segundos.");
    } finally {
      setEmailLoading(false);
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

  async function shareAll() {
    if (!subject || !body) return;
    try {
      await Share.share({ title: subject, message: `${subject}\n\n${body}` });
    } catch {}
  }

  async function openDoc(url: string) {
    if (!url) return;
    const full = url.startsWith("http") ? url : `${BACKEND}${url}`;
    if (Platform.OS === "web") {
      window.open(full, "_blank");
    } else {
      await Linking.openURL(full);
    }
  }

  const t = track.data;
  const canGenerateEmail = agency.trim().length > 0 && campaign.trim().length > 0;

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
          <Text style={[styles.eyebrow, { color: colors.brandPrimary }]}>
            PITCH · {deal.data ? "DOCS + E-MAIL" : "E-MAIL"}
          </Text>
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
          Fluxo em 2 passos: 1) gere os <Text style={{ fontWeight: "800", color: colors.onSurface }}>3 documentos executivos</Text>{" "}
          — one-pager da faixa (PDF), resumo do deal (PDF) e deck de apresentação (PPTX).{" "}
          2) escreva o e-mail — a IA referencia os 3 anexos que você acabou de gerar.
        </Text>

        {/* STEP 1 — Documentos executivos */}
        <Step
          number={1}
          label="3 documentos executivos (One-pager · Resumo · Deck)"
          done={!!docs}
        />

        <TouchableOpacity
          testID="generate-docs"
          onPress={generateDocs}
          disabled={docsLoading}
          activeOpacity={0.88}
          style={[
            styles.stepBtn,
            {
              backgroundColor: docs ? colors.surfaceSecondary : colors.brandPrimary,
              borderColor: colors.border,
              borderWidth: docs ? 1 : 0,
            },
          ]}
        >
          {docsLoading ? (
            <ActivityIndicator color={docs ? colors.onSurface : colors.onBrandPrimary} />
          ) : (
            <>
              <FileText
                color={docs ? colors.onSurface : colors.onBrandPrimary}
                size={16}
                strokeWidth={2.2}
              />
              <Text
                style={[
                  styles.stepBtnTxt,
                  { color: docs ? colors.onSurface : colors.onBrandPrimary },
                ]}
              >
                {docs ? "Regenerar os 3 documentos" : "Gerar one-pager + resumo + deck PPTX"}
              </Text>
            </>
          )}
        </TouchableOpacity>

        {docs?.documents.map((doc) => {
          const isDeck = doc.kind === "pitch_deck";
          return (
            <View
              key={doc.title}
              style={[
                styles.docCard,
                { backgroundColor: colors.surfaceSecondary, borderColor: isDeck ? colors.brandPrimary : colors.border, borderWidth: isDeck ? 1 : StyleSheet.hairlineWidth },
              ]}
            >
              <Text style={[styles.docKind, { color: isDeck ? colors.brandPrimary : colors.muted }]}>
                {isDeck ? "DECK PPTX · PRONTO PARA CLIENTE" : doc.kind === "deal_brief" ? "RESUMO DO DEAL · PDF" : "ONE-PAGER DA FAIXA · PDF"}
              </Text>
              <Text style={[styles.docTitle, { color: colors.onSurface }]}>{doc.title}</Text>
              {doc.sections.slice(0, 3).map((s) => (
                <View key={s.label} style={styles.docRow}>
                  <Text style={[styles.docLbl, { color: colors.muted }]}>
                    {s.label.toUpperCase()}
                  </Text>
                  <Text style={[styles.docVal, { color: colors.onSurfaceSecondary }]} numberOfLines={3}>
                    {s.value}
                  </Text>
                </View>
              ))}
              <TouchableOpacity
                onPress={() => openDoc(doc.download_url)}
                activeOpacity={0.85}
                style={[styles.docDownload, { borderColor: colors.border, backgroundColor: isDeck ? colors.brandPrimary : "transparent" }]}
              >
                <Download color={isDeck ? colors.onBrandPrimary : colors.brandPrimary} size={14} strokeWidth={2.2} />
                <Text style={[styles.docDownloadTxt, { color: isDeck ? colors.onBrandPrimary : colors.brandPrimary }]}>
                  Baixar {isDeck ? "PPTX" : "PDF"}
                </Text>
              </TouchableOpacity>
            </View>
          );
        })}

        {/* STEP 2 — E-mail */}
        <Step number={2} label="Escrever o e-mail de pitch" done={!!subject} />

        <FieldLabel label="Agência / Cliente" />
        <TextInput
          testID="pitch-agency"
          value={agency}
          onChangeText={setAgency}
          placeholder="ex: Suno United, AlmapBBDO…"
          placeholderTextColor={colors.muted}
          style={[
            styles.input,
            { color: colors.onSurface, backgroundColor: colors.surfaceSecondary, borderColor: colors.border },
          ]}
        />

        <FieldLabel label="Campanha" />
        <TextInput
          testID="pitch-campaign"
          value={campaign}
          onChangeText={setCampaign}
          placeholder="ex: Natura — Dia das Mães, filme hero 60s"
          placeholderTextColor={colors.muted}
          multiline
          style={[
            styles.input,
            styles.multiline,
            { color: colors.onSurface, backgroundColor: colors.surfaceSecondary, borderColor: colors.border },
          ]}
        />

        <FieldLabel label="Primeiro nome do contato · opcional" />
        <TextInput
          testID="pitch-contact"
          value={contactFirstName}
          onChangeText={setContactFirstName}
          placeholder="ex: Marina"
          placeholderTextColor={colors.muted}
          style={[
            styles.input,
            { color: colors.onSurface, backgroundColor: colors.surfaceSecondary, borderColor: colors.border },
          ]}
        />

        <TouchableOpacity
          testID="pitch-generate"
          onPress={generateEmail}
          disabled={emailLoading || !canGenerateEmail}
          activeOpacity={0.88}
          style={[
            styles.generateBtn,
            {
              backgroundColor: canGenerateEmail ? colors.brandPrimary : colors.surfaceTertiary,
              opacity: emailLoading ? 0.7 : 1,
            },
          ]}
        >
          {emailLoading ? (
            <ActivityIndicator color={colors.onBrandPrimary} />
          ) : (
            <>
              <Sparkles
                color={canGenerateEmail ? colors.onBrandPrimary : colors.muted}
                size={16}
                strokeWidth={2.2}
              />
              <Text
                style={[
                  styles.generateTxt,
                  { color: canGenerateEmail ? colors.onBrandPrimary : colors.muted },
                ]}
              >
                {subject ? "Regenerar e-mail" : "Gerar e-mail de pitch"}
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
              <Text style={[styles.emailLbl, { color: colors.muted }]}>ASSUNTO</Text>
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
                <Text
                  style={[
                    styles.actionTxt,
                    { color: copied ? colors.success : colors.onSurface },
                  ]}
                >
                  {copied ? "Copiado" : "Copiar"}
                </Text>
              </TouchableOpacity>
              <TouchableOpacity
                testID="pitch-share"
                onPress={shareAll}
                activeOpacity={0.85}
                style={[
                  styles.actionBtn,
                  { backgroundColor: colors.brandPrimary, borderColor: colors.brandPrimary },
                ]}
              >
                <Send color={colors.onBrandPrimary} size={16} strokeWidth={2.2} />
                <Text style={[styles.actionTxt, { color: colors.onBrandPrimary }]}>
                  Compartilhar
                </Text>
              </TouchableOpacity>
            </View>
          </View>
        )}
      </ScrollView>
    </View>
  );
}

function Step({ number, label, done }: { number: number; label: string; done: boolean }) {
  const { colors } = useTheme();
  return (
    <View style={styles.stepRow}>
      <View
        style={[
          styles.stepBadge,
          {
            backgroundColor: done ? colors.success : colors.brandPrimary,
          },
        ]}
      >
        {done ? (
          <Check color={colors.onBrandPrimary} size={14} strokeWidth={2.6} />
        ) : (
          <Text style={[styles.stepNum, { color: colors.onBrandPrimary }]}>{number}</Text>
        )}
      </View>
      <Text style={[styles.stepLbl, { color: colors.onSurface }]}>{label}</Text>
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

  stepRow: {
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
    marginTop: spacing.xxl,
    marginBottom: spacing.md,
  },
  stepBadge: {
    width: 26,
    height: 26,
    borderRadius: 13,
    justifyContent: "center",
    alignItems: "center",
  },
  stepNum: { fontSize: 13, fontWeight: "800" },
  stepLbl: { fontSize: 15, fontWeight: "700", letterSpacing: -0.2 },

  stepBtn: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 8,
    paddingVertical: 14,
    borderRadius: radius.pill,
    marginBottom: spacing.md,
  },
  stepBtnTxt: { fontSize: 14, fontWeight: "700", letterSpacing: 0.3 },

  docCard: {
    marginBottom: spacing.md,
    borderWidth: StyleSheet.hairlineWidth,
    borderRadius: radius.md,
    padding: spacing.md,
  },
  docTitle: { fontSize: 15, fontWeight: "800", letterSpacing: -0.2, marginBottom: 8 },
  docKind: { fontSize: 9, fontWeight: "800", letterSpacing: 1.6, marginBottom: 4 },
  docRow: { marginTop: 4 },
  docLbl: { fontSize: 9, fontWeight: "800", letterSpacing: 1.2 },
  docVal: { fontSize: 12, marginTop: 1, lineHeight: 16 },
  docDownload: {
    marginTop: 10,
    paddingVertical: 8,
    paddingHorizontal: 12,
    borderRadius: 999,
    borderWidth: 1,
    alignSelf: "flex-start",
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
  },
  docDownloadTxt: { fontSize: 11, fontWeight: "800", letterSpacing: 0.3 },

  fieldLbl: {
    fontSize: 10,
    fontWeight: "800",
    letterSpacing: 1.6,
    marginTop: spacing.lg,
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
    marginTop: spacing.xl,
  },
  generateTxt: { fontSize: 14, fontWeight: "800", letterSpacing: 0.3 },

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
