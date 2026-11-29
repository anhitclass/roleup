import { LinearGradient } from "expo-linear-gradient";
import { StyleSheet, Text } from "react-native";

import { personaGradient } from "./gradients";

export function Avatar({ emoji, color, size = 44 }: { emoji: string; color?: string | null; size?: number }) {
  return (
    <LinearGradient
      colors={personaGradient(color)}
      start={{ x: 0, y: 0 }}
      end={{ x: 1, y: 1 }}
      style={[styles.circle, { width: size, height: size, borderRadius: size / 2 }]}
    >
      <Text style={{ fontSize: size * 0.5, lineHeight: size * 0.62 }}>{emoji}</Text>
    </LinearGradient>
  );
}

const styles = StyleSheet.create({
  circle: { alignItems: "center", justifyContent: "center", borderWidth: 2, borderColor: "#FFFFFF" },
});
