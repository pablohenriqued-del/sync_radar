import { View, StyleSheet, ViewProps } from "react-native";
import { BlurView } from "expo-blur";
import { colors as _c, useTheme } from "@/src/theme";

type Props = ViewProps & {
  intensity?: number;
  tint?: "dark" | "light";
  children?: React.ReactNode;
  radius?: number;
};

export function GlassCard({
  children,
  style,
  intensity = 40,
  tint = "dark",
  radius = 20,
  ...rest
}: Props) {
  const { colors } = useTheme();
  return (
    <View
      style={[
        styles.wrap,
        {
          borderRadius: radius,
          borderColor: colors.border,
          backgroundColor: "rgba(18,18,18,0.72)",
        },
        style,
      ]}
      {...rest}
    >
      <BlurView
        intensity={intensity}
        tint={tint}
        style={[StyleSheet.absoluteFillObject, { borderRadius: radius }]}
      />
      <View style={{ position: "relative" }}>{children}</View>
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: {
    overflow: "hidden",
    borderWidth: StyleSheet.hairlineWidth,
  },
});
