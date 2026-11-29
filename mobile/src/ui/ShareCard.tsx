import { LinearGradient } from "expo-linear-gradient";
import { forwardRef, type ComponentRef } from "react";
import { Image, StyleSheet, Text, View } from "react-native";

import type { Gradient } from "./gradients";
import { fonts } from "./theme";

type Stat = { label: string; value: string };
type Props = { colors: Gradient; emoji: string; title: string; subtitle?: string; big?: string; stats?: Stat[]; footer: string };

/** Share karne layak card: isi ki photo banakar WhatsApp ya Instagram par jaati hai. */
export type CardRef = ComponentRef<typeof View>;

export const ShareCard = forwardRef<CardRef, Props>(function ShareCard({ colors, emoji, title, subtitle, big, stats, footer }, ref) {
  return (
    <View ref={ref} collapsable={false} style={styles.wrap}>
      <LinearGradient colors={colors} start={{ x: 0, y: 0 }} end={{ x: 1, y: 1 }} style={styles.card}>
        <View style={[styles.bubble, styles.bubbleOne]} />
        <View style={[styles.bubble, styles.bubbleTwo]} />
        <View style={styles.brandRow}>
          <Image source={require("../../assets/icon.png")} style={styles.logo} />
          <Text style={styles.brand}>RoleUp</Text>
        </View>
        <Text style={styles.emoji}>{emoji}</Text>
        <Text style={styles.title}>{title}</Text>
        {subtitle ? <Text style={styles.subtitle}>{subtitle}</Text> : null}
        {big ? <Text style={styles.big}>{big}</Text> : null}
        {stats?.length ? (
          <View style={styles.grid}>
            {stats.map((stat) => (
              <View key={stat.label} style={styles.stat}>
                <Text style={styles.statValue}>{stat.value}</Text>
                <Text style={styles.statLabel}>{stat.label}</Text>
              </View>
            ))}
          </View>
        ) : null}
        <Text style={styles.footer}>{footer}</Text>
      </LinearGradient>
    </View>
  );
});

const styles = StyleSheet.create({
  wrap: { borderRadius: 26, overflow: "hidden" },
  card: { padding: 22, gap: 6, minHeight: 300, overflow: "hidden" },
  bubble: { position: "absolute", borderRadius: 999, backgroundColor: "rgba(255,255,255,0.12)" },
  bubbleOne: { width: 220, height: 220, top: -80, right: -60 },
  bubbleTwo: { width: 140, height: 140, bottom: -50, left: -40 },
  brandRow: { flexDirection: "row", alignItems: "center", gap: 8 },
  logo: { width: 28, height: 28, borderRadius: 8 },
  brand: { color: "#FFFFFF", fontFamily: fonts.bodyBold, fontSize: 16, letterSpacing: 0.5 },
  emoji: { fontSize: 54, marginTop: 10 },
  title: { color: "#FFFFFF", fontFamily: fonts.bodyBold, fontSize: 24 },
  subtitle: { color: "rgba(255,255,255,0.9)", fontFamily: fonts.bodyMedium, fontSize: 15 },
  big: { color: "#FFFFFF", fontFamily: fonts.handBold, fontSize: 44, marginTop: 4 },
  grid: { flexDirection: "row", flexWrap: "wrap", gap: 10, marginTop: 12 },
  stat: { width: "47%", backgroundColor: "rgba(255,255,255,0.16)", borderRadius: 16, padding: 12 },
  statValue: { color: "#FFFFFF", fontFamily: fonts.bodyBold, fontSize: 22 },
  statLabel: { color: "rgba(255,255,255,0.88)", fontFamily: fonts.body, fontSize: 13 },
  footer: { color: "rgba(255,255,255,0.85)", fontFamily: fonts.body, fontSize: 12, marginTop: 16 },
});
