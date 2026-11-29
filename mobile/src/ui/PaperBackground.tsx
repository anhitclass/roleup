import { StyleSheet, Text, View } from "react-native";

import { colors, MARGIN_X } from "./theme";

const LINES = Array.from({ length: 48 }, (_, index) => index);
const DOODLES = [
  { emoji: "⭐", top: 140, right: 22, rotate: "-12deg" },
  { emoji: "✏️", top: 420, left: 14, rotate: "18deg" },
  { emoji: "🏆", top: 680, right: 30, rotate: "8deg" },
  { emoji: "📚", top: 940, left: 20, rotate: "-6deg" },
];

/** School copy jaisa background: halki neeli lines, laal margin aur kuch doodles. */
export function PaperBackground() {
  return (
    <View pointerEvents="none" style={StyleSheet.absoluteFill}>
      {LINES.map((line) => (
        <View key={line} style={[styles.line, { top: 36 + line * 30 }]} />
      ))}
      <View style={styles.margin} />
      {DOODLES.map((doodle) => (
        <Text
          key={doodle.emoji}
          style={[
            styles.doodle,
            { top: doodle.top, left: doodle.left, right: doodle.right, transform: [{ rotate: doodle.rotate }] },
          ]}
        >
          {doodle.emoji}
        </Text>
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  line: { position: "absolute", left: 0, right: 0, height: 1, backgroundColor: colors.rule, opacity: 0.5 },
  margin: { position: "absolute", top: 0, bottom: 0, left: MARGIN_X, width: 1.5, backgroundColor: colors.margin, opacity: 0.25 },
  doodle: { position: "absolute", fontSize: 30, opacity: 0.16 },
});
