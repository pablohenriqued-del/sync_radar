import { Tabs } from "expo-router";
import { BlurView } from "expo-blur";
import { StyleSheet, Platform, View } from "react-native";
import { Radar, Sparkles, Inbox, Flame, Briefcase } from "lucide-react-native";

import { useTheme } from "@/src/theme";

export default function TabsLayout() {
  const { colors } = useTheme();

  return (
    <Tabs
      screenOptions={{
        headerShown: false,
        tabBarActiveTintColor: colors.brandPrimary,
        tabBarInactiveTintColor: colors.muted,
        tabBarShowLabel: true,
        tabBarLabelStyle: {
          fontSize: 10,
          fontWeight: "700",
          letterSpacing: 0.6,
          textTransform: "uppercase",
        },
        tabBarItemStyle: { alignSelf: "center" },
        tabBarStyle: {
          position: "absolute",
          backgroundColor: "rgba(6,6,7,0.85)",
          borderTopColor: colors.border,
          borderTopWidth: StyleSheet.hairlineWidth,
          ...(Platform.OS === "web" ? { height: 64 } : {}),
        },
        tabBarBackground: () =>
          Platform.OS === "web" ? (
            <View style={[StyleSheet.absoluteFill, { backgroundColor: "rgba(6,6,7,0.95)" }]} />
          ) : (
            <BlurView tint="dark" intensity={60} style={StyleSheet.absoluteFill} />
          ),
      }}
    >
      <Tabs.Screen
        name="index"
        options={{
          title: "Radar",
          tabBarIcon: ({ color, size }) => <Radar color={color} size={size ?? 22} strokeWidth={1.8} />,
        }}
      />
      <Tabs.Screen
        name="search"
        options={{
          title: "Vibe",
          tabBarIcon: ({ color, size }) => (
            <Sparkles color={color} size={size ?? 22} strokeWidth={1.8} />
          ),
        }}
      />
      <Tabs.Screen
        name="briefings"
        options={{
          title: "Briefings",
          tabBarIcon: ({ color, size }) => (
            <Inbox color={color} size={size ?? 22} strokeWidth={1.8} />
          ),
        }}
      />
      <Tabs.Screen
        name="trends"
        options={{
          title: "Trends",
          tabBarIcon: ({ color, size }) => (
            <Flame color={color} size={size ?? 22} strokeWidth={1.8} />
          ),
        }}
      />
      <Tabs.Screen
        name="business"
        options={{
          title: "Business",
          tabBarIcon: ({ color, size }) => (
            <Briefcase color={color} size={size ?? 22} strokeWidth={1.8} />
          ),
        }}
      />
    </Tabs>
  );
}
