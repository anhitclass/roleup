import { ActivityIndicator, Pressable, StyleSheet, Text } from "react-native";

import { colors, fonts } from "./theme";

type Props = {
  label: string;
  onPress: () => void;
  kind?: "primary" | "outline" | "quiet" | "danger";
  disabled?: boolean;
  loading?: boolean;
};

export function Button({ label, onPress, kind = "primary", disabled = false, loading = false }: Props) {
  const inactive = disabled || loading;
  return (
    <Pressable
      onPress={onPress}
      disabled={inactive}
      accessibilityRole="button"
      accessibilityState={{ disabled: inactive, busy: loading }}
      style={({ pressed }) => [styles.base, styles[kind], inactive && styles.inactive, pressed && styles.pressed]}
    >
      {loading ? (
        <ActivityIndicator color={kind === "primary" ? colors.paper : colors.ink} />
      ) : (
        <Text style={[styles.label, labelStyle[kind]]}>{label}</Text>
      )}
    </Pressable>
  );
}

const styles = StyleSheet.create({
  base: {
    minHeight: 50,
    borderRadius: 12,
    paddingHorizontal: 20,
    alignItems: "center",
    justifyContent: "center",
  },
  primary: { backgroundColor: colors.ink },
  outline: { borderWidth: 1.5, borderColor: colors.ink, backgroundColor: colors.white },
  quiet: { minHeight: 40, paddingHorizontal: 8 },
  danger: { minHeight: 40, paddingHorizontal: 8 },
  inactive: { opacity: 0.45 },
  pressed: { opacity: 0.75 },
  label: { fontFamily: fonts.bodyBold, fontSize: 16, includeFontPadding: false },
});

const labelStyle = StyleSheet.create({
  primary: { color: colors.paper },
  outline: { color: colors.ink },
  quiet: { color: colors.ink, textDecorationLine: "underline" },
  danger: { color: colors.margin, textDecorationLine: "underline" },
});
