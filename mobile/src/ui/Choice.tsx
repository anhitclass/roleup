import { Pressable, StyleSheet, Text, View } from "react-native";

import { colors, fonts } from "./theme";

export type Option<T> = { value: T; label: string; hint?: string };

type Props<T> = {
  options: Option<T>[];
  value: T | undefined;
  onChange: (value: T) => void;
};

export function Choice<T extends string | number>({ options, value, onChange }: Props<T>) {
  return (
    <View style={styles.wrap} accessibilityRole="radiogroup">
      {options.map((option) => {
        const selected = option.value === value;
        return (
          <Pressable
            key={String(option.value)}
            onPress={() => onChange(option.value)}
            accessibilityRole="radio"
            accessibilityState={{ selected }}
            style={({ pressed }) => [styles.chip, selected && styles.chipOn, pressed && styles.pressed]}
          >
            <Text style={[styles.label, selected && styles.labelOn]}>{option.label}</Text>
            {option.hint ? <Text style={[styles.hint, selected && styles.hintOn]}>{option.hint}</Text> : null}
          </Pressable>
        );
      })}
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: { flexDirection: "row", flexWrap: "wrap", gap: 10 },
  chip: {
    minHeight: 44,
    paddingHorizontal: 16,
    paddingVertical: 8,
    borderRadius: 22,
    borderWidth: 1.5,
    borderColor: colors.rule,
    backgroundColor: colors.white,
    justifyContent: "center",
  },
  chipOn: { borderColor: colors.ink, backgroundColor: colors.ink },
  pressed: { opacity: 0.8 },
  label: { fontFamily: fonts.bodyMedium, fontSize: 15, color: colors.ink, includeFontPadding: false },
  labelOn: { color: colors.paper },
  hint: { fontFamily: fonts.body, fontSize: 12, color: colors.pencil, includeFontPadding: false },
  hintOn: { color: colors.rule },
});
