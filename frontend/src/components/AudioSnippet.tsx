import { useEffect, useRef, useState } from "react";
import { Platform, View, TouchableOpacity, Text, StyleSheet, ActivityIndicator } from "react-native";
import { useAudioPlayer, useAudioPlayerStatus } from "expo-audio";
import * as Haptics from "expo-haptics";
import { Play, Pause } from "lucide-react-native";
import { useTheme } from "@/src/theme";

type Props = {
  uri?: string;
  peakSec: number; // seconds offset to start preview at
  snippetSec?: number; // default 15
  onProgress?: (p: number) => void; // 0..1
};

/**
 * Real audio player: loads a Pixabay-style mp3, seeks to peakSec, plays for
 * snippetSec seconds then pauses & resets. Works on web + native via expo-audio.
 */
export function AudioSnippet({ uri, peakSec, snippetSec = 15, onProgress }: Props) {
  const { colors } = useTheme();
  const player = useAudioPlayer(uri ? { uri } : null);
  const status = useAudioPlayerStatus(player);
  const [seeking, setSeeking] = useState(false);
  const stopAtRef = useRef<number | null>(null);

  // When buffered for the first time, seek to peakSec so the user hears the hook.
  useEffect(() => {
    if (!uri || !status.isLoaded) return;
    if (!stopAtRef.current && status.currentTime < 0.2) {
      player.seekTo(peakSec).catch(() => {});
    }
  }, [status.isLoaded, uri, peakSec, player, status.currentTime]);

  // Auto-stop after snippetSec from peak.
  useEffect(() => {
    if (!status.isLoaded || !status.playing) return;
    if (stopAtRef.current && status.currentTime >= stopAtRef.current) {
      player.pause();
      player.seekTo(peakSec).catch(() => {});
      stopAtRef.current = null;
      onProgress?.(0);
      return;
    }
    if (onProgress && stopAtRef.current) {
      const start = stopAtRef.current - snippetSec;
      const p = Math.max(0, Math.min(1, (status.currentTime - start) / snippetSec));
      onProgress(p);
    }
  }, [status.currentTime, status.playing, status.isLoaded, snippetSec, peakSec, player, onProgress]);

  async function toggle() {
    if (!uri) return;
    if (Platform.OS !== "web") Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Medium);
    if (status.playing) {
      player.pause();
      return;
    }
    setSeeking(true);
    try {
      // Reseek to peak before each playback
      if (status.currentTime < peakSec || status.currentTime > peakSec + snippetSec) {
        await player.seekTo(peakSec);
      }
      stopAtRef.current = peakSec + snippetSec;
      player.play();
    } finally {
      setSeeking(false);
    }
  }

  const disabled = !uri || !status.isLoaded || seeking;

  return (
    <View style={styles.wrap}>
      <TouchableOpacity
        testID="audio-snippet-play"
        onPress={toggle}
        disabled={disabled}
        activeOpacity={0.85}
        style={[
          styles.btn,
          {
            backgroundColor: disabled ? colors.surfaceTertiary : colors.brandPrimary,
            opacity: disabled ? 0.6 : 1,
          },
        ]}
      >
        {seeking || !status.isLoaded ? (
          <ActivityIndicator color={colors.onBrandPrimary} />
        ) : status.playing ? (
          <Pause color={colors.onBrandPrimary} size={22} strokeWidth={2.2} />
        ) : (
          <Play color={colors.onBrandPrimary} size={22} strokeWidth={2.2} fill={colors.onBrandPrimary} />
        )}
      </TouchableOpacity>
      <View style={{ flex: 1, marginLeft: 12 }}>
        <Text style={[styles.title, { color: colors.onSurface }]}>
          Prévia de {snippetSec}s · pico @ {Math.floor(peakSec)}s
        </Text>
        <Text style={[styles.sub, { color: colors.muted }]}>
          {status.playing ? "tocando trecho…" : "toque para ouvir o trecho mais marcante"}
        </Text>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: { flexDirection: "row", alignItems: "center" },
  btn: {
    width: 48,
    height: 48,
    borderRadius: 24,
    justifyContent: "center",
    alignItems: "center",
  },
  title: { fontSize: 13, fontWeight: "700", letterSpacing: -0.2 },
  sub: { fontSize: 11, marginTop: 2 },
});
