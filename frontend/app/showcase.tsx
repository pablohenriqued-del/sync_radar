import {
  View,
  Text,
  StyleSheet,
  TouchableOpacity,
  ActivityIndicator,
  Dimensions,
  Platform,
  Linking,
  Alert,
} from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { useRouter } from "expo-router";
import { useEvent } from "expo";
import { useVideoPlayer, VideoView } from "expo-video";
import { useCallback, useEffect, useState } from "react";
import * as Haptics from "expo-haptics";
import * as FileSystem from "expo-file-system/legacy";
import { ChevronLeft, Play, Pause, RotateCcw, Film, FileDown, Download } from "lucide-react-native";

import { useTheme, spacing, radius } from "@/src/theme";

const BACKEND_URL = process.env.EXPO_PUBLIC_BACKEND_URL;
const VIDEO_URL = `${BACKEND_URL}/api/showcase.mp4`;
const PPTX_URL = `${BACKEND_URL}/api/showcase.pptx`;

export default function Showcase() {
  const insets = useSafeAreaInsets();
  const router = useRouter();
  const { colors } = useTheme();
  const [loading, setLoading] = useState(true);

  const player = useVideoPlayer(VIDEO_URL, (p) => {
    p.loop = false;
    p.muted = false;
    p.timeUpdateEventInterval = 0.25;
    p.play();
  });

  const { status } = useEvent(player, "statusChange", {
    status: player.status,
  });
  const { isPlaying } = useEvent(player, "playingChange", {
    isPlaying: player.playing,
  });

  // Flip loading off once ready
  useEffect(() => {
    if (status === "readyToPlay" && loading) setLoading(false);
  }, [status, loading]);

  const toggle = useCallback(() => {
    if (Platform.OS !== "web") Haptics.selectionAsync();
    if (player.playing) player.pause();
    else player.play();
  }, [player]);

  const restart = useCallback(() => {
    if (Platform.OS !== "web") Haptics.selectionAsync();
    player.currentTime = 0;
    player.play();
  }, [player]);

  const [downloading, setDownloading] = useState(false);
  const downloadPptx = useCallback(async () => {
    if (Platform.OS !== "web") Haptics.selectionAsync();
    if (Platform.OS === "web") {
      // Browser: trigger native download via anchor tag
      try {
        // @ts-ignore
        const a = document.createElement("a");
        a.href = PPTX_URL;
        a.download = "sync-radar-showcase.pptx";
        // @ts-ignore
        document.body.appendChild(a);
        a.click();
        // @ts-ignore
        document.body.removeChild(a);
      } catch (e) {
        Linking.openURL(PPTX_URL);
      }
      return;
    }
    // Native: save to cache and share
    try {
      setDownloading(true);
      const fileUri =
        (FileSystem as any).cacheDirectory + "sync-radar-showcase.pptx";
      const dl = await FileSystem.downloadAsync(PPTX_URL, fileUri);
      setDownloading(false);
      const Sharing = await import("expo-sharing").catch(() => null as any);
      if (Sharing && (await Sharing.isAvailableAsync())) {
        await Sharing.shareAsync(dl.uri, {
          mimeType:
            "application/vnd.openxmlformats-officedocument.presentationml.presentation",
          dialogTitle: "Sync Radar · Apresentação executiva",
          UTI: "com.microsoft.powerpoint.pptx",
        });
      } else {
        Alert.alert("Baixado", `Arquivo salvo em:\n${dl.uri}`);
      }
    } catch (e: any) {
      setDownloading(false);
      Alert.alert(
        "Erro ao baixar",
        e?.message ?? "Tente novamente em alguns segundos.",
      );
    }
  }, []);

  const { width } = Dimensions.get("window");
  const videoW = width;
  const videoH = Math.round(width * (16 / 9));

  return (
    <View style={[styles.root, { backgroundColor: "#000" }]} testID="showcase">
      <View style={[styles.topBar, { paddingTop: insets.top + 8 }]}>
        <TouchableOpacity
          testID="showcase-back"
          onPress={() =>
            router.canGoBack() ? router.back() : router.replace("/(tabs)")
          }
          style={[styles.pillBtn, { backgroundColor: "rgba(255,255,255,0.08)" }]}
          activeOpacity={0.85}
        >
          <ChevronLeft color="#FFFFFF" size={22} strokeWidth={2} />
        </TouchableOpacity>
        <View style={{ flex: 1 }}>
          <Text style={[styles.eyebrow, { color: colors.brandPrimary }]}>
            EXECUTIVE SHOWCASE
          </Text>
          <Text style={styles.title}>Sync Radar · 2 min</Text>
        </View>
        <View
          style={[styles.chip, { backgroundColor: "rgba(255,255,255,0.08)" }]}
        >
          <Film color="#FFFFFF" size={12} strokeWidth={2} />
          <Text style={styles.chipTxt}>MP4</Text>
        </View>
      </View>

      <View style={styles.videoWrap}>
        <VideoView
          player={player}
          style={{ width: videoW, height: videoH }}
          contentFit="contain"
          nativeControls={false}
          allowsFullscreen
          allowsPictureInPicture={false}
        />
        {loading && (
          <View style={styles.loader} pointerEvents="none">
            <ActivityIndicator color={colors.brandPrimary} size="large" />
            <Text style={styles.loaderTxt}>Carregando showcase…</Text>
          </View>
        )}
      </View>

      <TouchableOpacity
        testID="download-pptx"
        onPress={downloadPptx}
        activeOpacity={0.88}
        disabled={downloading}
        style={[
          styles.pptxBtn,
          { backgroundColor: colors.brandPrimary, opacity: downloading ? 0.6 : 1 },
        ]}
      >
        {downloading ? (
          <ActivityIndicator color="#FFFFFF" size="small" />
        ) : (
          <FileDown color="#FFFFFF" size={18} strokeWidth={2.2} />
        )}
        <View style={{ flex: 1, marginLeft: 10 }}>
          <Text style={styles.pptxTitle}>
            {downloading ? "Baixando…" : "Baixar apresentação (PPTX)"}
          </Text>
          <Text style={styles.pptxSub}>
            20 slides · português · todas as features
          </Text>
        </View>
        <Download color="#FFFFFF" size={18} strokeWidth={2} />
      </TouchableOpacity>

      <View style={[styles.controls, { paddingBottom: insets.bottom + 16 }]}>
        <TouchableOpacity
          testID="showcase-restart"
          onPress={restart}
          style={[
            styles.ctrlBtn,
            { backgroundColor: "rgba(255,255,255,0.08)" },
          ]}
          activeOpacity={0.85}
        >
          <RotateCcw color="#FFFFFF" size={18} strokeWidth={2} />
        </TouchableOpacity>
        <TouchableOpacity
          testID="showcase-play"
          onPress={toggle}
          style={[styles.playBtn, { backgroundColor: colors.brandPrimary }]}
          activeOpacity={0.88}
        >
          {isPlaying ? (
            <Pause color="#FFFFFF" size={22} strokeWidth={2.4} fill="#FFFFFF" />
          ) : (
            <Play color="#FFFFFF" size={22} strokeWidth={2.4} fill="#FFFFFF" />
          )}
          <Text style={styles.playTxt}>{isPlaying ? "Pausar" : "Play"}</Text>
        </TouchableOpacity>
        <View style={{ width: 44 }} />
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1 },
  topBar: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    paddingHorizontal: spacing.lg,
    paddingBottom: spacing.md,
  },
  pillBtn: {
    width: 40,
    height: 40,
    borderRadius: 20,
    justifyContent: "center",
    alignItems: "center",
  },
  eyebrow: { fontSize: 10, fontWeight: "800", letterSpacing: 2 },
  title: { color: "#FFFFFF", fontSize: 18, fontWeight: "700", letterSpacing: -0.3, marginTop: 2 },
  chip: {
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    paddingHorizontal: 10,
    paddingVertical: 6,
    borderRadius: 999,
  },
  chipTxt: { color: "#FFFFFF", fontSize: 10, fontWeight: "800", letterSpacing: 1 },
  videoWrap: {
    flex: 1,
    backgroundColor: "#000",
    alignItems: "center",
    justifyContent: "center",
  },
  loader: {
    position: "absolute",
    alignItems: "center",
    gap: 12,
  },
  loaderTxt: {
    color: "rgba(255,255,255,0.6)",
    fontSize: 12,
    fontWeight: "600",
    letterSpacing: 0.5,
  },
  controls: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    paddingHorizontal: spacing.lg,
    paddingTop: 16,
    gap: 12,
  },
  ctrlBtn: {
    width: 44,
    height: 44,
    borderRadius: 22,
    justifyContent: "center",
    alignItems: "center",
  },
  playBtn: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 10,
    paddingHorizontal: 32,
    paddingVertical: 14,
    borderRadius: 999,
    minWidth: 180,
  },
  playTxt: {
    color: "#FFFFFF",
    fontSize: 15,
    fontWeight: "800",
    letterSpacing: 0.4,
  },
  pptxBtn: {
    flexDirection: "row",
    alignItems: "center",
    marginHorizontal: spacing.lg,
    marginTop: 12,
    paddingHorizontal: 18,
    paddingVertical: 14,
    borderRadius: 16,
  },
  pptxTitle: {
    color: "#FFFFFF",
    fontSize: 14,
    fontWeight: "800",
    letterSpacing: -0.1,
  },
  pptxSub: {
    color: "rgba(255,255,255,0.78)",
    fontSize: 11,
    marginTop: 2,
    letterSpacing: 0.1,
  },
});
