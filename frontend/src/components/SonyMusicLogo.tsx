import { View, Text, StyleSheet } from "react-native";
import Svg, { Circle } from "react-native-svg";

type Props = {
  size?: number;
  color?: string;
  compact?: boolean;
};

/**
 * Sony Music-inspired mark: red hexagonal dot cluster forming a filled circle
 * + "SONY MUSIC" wordmark below. Vector, scales to any size.
 */
export function SonyMusicLogo({ size = 44, color = "#D91627", compact = false }: Props) {
  const grid = 9;
  const step = size / (grid + 1);
  const cx = size / 2;
  const cy = size / 2;
  const radius = size / 2 - step * 0.4;

  const dots: [number, number, number][] = [];
  for (let r = 0; r < grid; r++) {
    for (let c = 0; c < grid; c++) {
      const x = (c + 0.5) * step + (r % 2 === 0 ? step * 0.25 : -step * 0.25) + step * 0.5;
      const y = (r + 0.75) * step;
      const dx = x - cx;
      const dy = y - cy;
      if (dx * dx + dy * dy <= radius * radius) {
        // slightly larger dots near the center
        const distFromCenter = Math.sqrt(dx * dx + dy * dy) / radius;
        const dotR = step * (0.4 - distFromCenter * 0.05);
        dots.push([x, y, dotR]);
      }
    }
  }

  const wordSize = compact ? size * 0.16 : size * 0.2;

  return (
    <View style={[styles.wrap, compact && { gap: 1 }]}>
      <Svg width={size} height={size}>
        {dots.map(([x, y, r], i) => (
          <Circle key={i} cx={x} cy={y} r={r} fill={color} />
        ))}
      </Svg>
      <Text
        style={{
          color: "#FFFFFF",
          fontSize: wordSize,
          fontWeight: "900",
          letterSpacing: wordSize * 0.24,
          fontFamily: "System",
          textAlign: "center",
        }}
      >
        SONY MUSIC
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: {
    alignItems: "center",
    gap: 3,
  },
});
