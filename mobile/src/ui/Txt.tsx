import { StyleSheet, Text, type TextProps } from "react-native";

import { colors, fonts } from "./theme";

type Variant = "title" | "heading" | "hand" | "body" | "bodyMedium" | "small" | "label" | "marks";

export function Txt({ variant = "body", style, ...rest }: TextProps & { variant?: Variant }) {
  return <Text {...rest} style={[styles.base, styles[variant], style]} />;
}

const styles = StyleSheet.create({
  base: { includeFontPadding: false },
  title: { fontFamily: fonts.handBold, fontSize: 32, lineHeight: 40, color: colors.ink },
  heading: { fontFamily: fonts.handBold, fontSize: 23, lineHeight: 30, color: colors.ink },
  hand: { fontFamily: fonts.hand, fontSize: 18, lineHeight: 26, color: colors.margin },
  body: { fontFamily: fonts.body, fontSize: 16, lineHeight: 23, color: colors.ink },
  bodyMedium: { fontFamily: fonts.bodyMedium, fontSize: 16, lineHeight: 22, color: colors.ink },
  small: { fontFamily: fonts.body, fontSize: 13, lineHeight: 18, color: colors.pencil },
  label: { fontFamily: fonts.bodyMedium, fontSize: 14, lineHeight: 20, color: colors.pencil },
  marks: { fontFamily: fonts.handBold, fontSize: 20, lineHeight: 26, color: colors.tick },
});
