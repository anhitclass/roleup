import { StyleSheet, View } from "react-native";

import { colors } from "./theme";

export function ProgressBar({
  value,
  color = colors.ink,
  trackColor = colors.paperDeep,
}: {
  value: number;
  color?: string;
  trackColor?: string;
}) {
  const percent = Math.max(0, Math.min(1, value)) * 100;
  return (
    <View
      style={[styles.track, { backgroundColor: trackColor }]}
      accessibilityRole="progressbar"
      accessibilityValue={{ min: 0, max: 100, now: Math.round(percent) }}
    >
      <View style={[styles.fill, { width: `${percent}%`, backgroundColor: color }]} />
    </View>
  );
}

const styles = StyleSheet.create({
  track: { height: 6, borderRadius: 3, backgroundColor: colors.paperDeep, overflow: "hidden" },
  fill: { height: 6, borderRadius: 3 },
});
