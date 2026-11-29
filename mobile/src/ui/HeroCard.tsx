import { LinearGradient } from "expo-linear-gradient";
import type { ReactNode } from "react";
import { StyleSheet, Text, View, type StyleProp, type ViewStyle } from "react-native";

import { fonts } from "./theme";
import type { Gradient } from "./gradients";

type Props = { colors: Gradient; sticker?: string; children: ReactNode; style?: StyleProp<ViewStyle> };

/** Rangeen hero card: gradient, halke gol "bubbles" aur ek bada sticker emoji. */
export function HeroCard({ colors, sticker, children, style }: Props) {
  return (
    <LinearGradient colors={colors} start={{ x: 0, y: 0 }} end={{ x: 1, y: 1 }} style={[styles.card, style]}>
      <View style={[styles.bubble, styles.bubbleOne]} />
      <View style={[styles.bubble, styles.bubbleTwo]} />
      <View style={[styles.bubble, styles.bubbleThree]} />
      {sticker ? (
        <Text style={styles.sticker} accessibilityElementsHidden importantForAccessibility="no-hide-descendants">
          {sticker}
        </Text>
      ) : null}
      <View style={styles.content}>{children}</View>
    </LinearGradient>
  );
}

export function HeroChip({ label }: { label: string }) {
  return (
    <View style={styles.chip}>
      <Text style={styles.chipText}>{label}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  card: { borderRadius: 24, padding: 20, overflow: "hidden", minHeight: 150 },
  bubble: { position: "absolute", borderRadius: 999, backgroundColor: "rgba(255,255,255,0.12)" },
  bubbleOne: { width: 190, height: 190, top: -70, right: -50 },
  bubbleTwo: { width: 120, height: 120, bottom: -50, left: -30 },
  bubbleThree: { width: 46, height: 46, top: 24, right: 120, backgroundColor: "rgba(255,255,255,0.18)" },
  sticker: { position: "absolute", right: 16, top: 14, fontSize: 60, lineHeight: 72, transform: [{ rotate: "12deg" }] },
  content: { gap: 6, paddingRight: 64 },
  chip: {
    alignSelf: "flex-start",
    paddingVertical: 5,
    paddingHorizontal: 12,
    borderRadius: 16,
    backgroundColor: "rgba(255,255,255,0.2)",
  },
  chipText: { fontFamily: fonts.bodyMedium, fontSize: 13, color: "#FFFFFF", includeFontPadding: false },
});
