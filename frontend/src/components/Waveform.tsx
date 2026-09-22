import { View, StyleSheet } from "react-native";
import { useTheme } from "@/src/theme";
import { useMemo } from "react";

type Props = {
  bars?: number;
  seed?: number;
  height?: number;
  progress?: number; // 0..1
  peakSec?: number; // seconds where the peak is
  totalSec?: number;
};

export function Waveform({
  bars = 56,
  seed = 42,
  height = 96,
  progress = 0,
  peakSec,
  totalSec,
}: Props) {
  const { colors } = useTheme();

  const heights = useMemo(() => {
    // deterministic pseudo-random
    const out: number[] = [];
    let s = seed;
    const rand = () => {
      s = (s * 9301 + 49297) % 233280;
      return s / 233280;
    };
    const peakIdx =
      peakSec && totalSec ? Math.floor((peakSec / totalSec) * bars) : Math.floor(bars * 0.6);
    for (let i = 0; i < bars; i++) {
      const distFromPeak = Math.abs(i - peakIdx) / bars;
      const envelope = Math.max(0.2, 1 - distFromPeak * 1.4);
      const jitter = 0.35 + rand() * 0.65;
      out.push(envelope * jitter);
    }
    return out;
  }, [bars, seed, peakSec, totalSec]);

  const progressBar = Math.floor(progress * bars);

  return (
    <View style={[styles.row, { height }]}>
      {heights.map((h, i) => {
        const active = i <= progressBar;
        return (
          <View
            key={i}
            style={{
              width: 3,
              height: Math.max(4, h * height),
              backgroundColor: active ? colors.brandPrimary : colors.borderStrong,
              borderRadius: 2,
              marginHorizontal: 1.5,
              opacity: active ? 1 : 0.7,
            }}
          />
        );
      })}
    </View>
  );
}

const styles = StyleSheet.create({
  row: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
  },
});
