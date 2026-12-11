import { LinearGradient } from "expo-linear-gradient";
import { Pressable, StyleSheet, Text, View } from "react-native";

import { useI18n } from "../i18n";
import { timeAgo } from "../lib/time";
import type { FeedPost } from "../lib/types";
import { Avatar } from "./Avatar";
import { styleGradient } from "./gradients";
import { colors, fonts } from "./theme";
import { Txt } from "./Txt";

type Props = { post: FeedPost; onCheer: () => void; onMenu: () => void };

export function FeedCard({ post, onCheer, onMenu }: Props) {
  const { t } = useI18n();
  const meta = `${post.level_name}, ${timeAgo(post.created_at, t)}`;

  if (post.kind === "achievement") {
    return (
      <LinearGradient
        colors={styleGradient(post.style, post.persona_color)}
        start={{ x: 0, y: 0 }}
        end={{ x: 1, y: 1 }}
        style={styles.achievement}
      >
        <View style={styles.bubble} />
        <View style={styles.row}>
          <View style={styles.medal}>
            <Text style={styles.medalEmoji}>{post.emoji}</Text>
          </View>
          <View style={styles.flex}>
            <Txt variant="heading" style={styles.light}>
              {post.text}
            </Txt>
            <Txt variant="small" style={styles.lightSoft}>
              {post.persona_emoji} {meta}
            </Txt>
          </View>
        </View>
        <Footer post={post} light onCheer={onCheer} onMenu={onMenu} />
      </LinearGradient>
    );
  }

  return (
    <View style={[styles.story, { borderLeftColor: post.persona_color }]}>
      <View style={styles.row}>
        <Avatar emoji={post.persona_emoji} color={post.persona_color} size={42} />
        <View style={styles.flex}>
          <Txt variant="bodyMedium">{post.username}</Txt>
          <Txt variant="small">{meta}</Txt>
        </View>
        <View style={styles.tag}>
          <Text style={styles.tagEmoji}>{post.emoji}</Text>
        </View>
      </View>
      <Text style={styles.storyText}>{post.text}</Text>
      <Footer post={post} onCheer={onCheer} onMenu={onMenu} />
    </View>
  );
}

function Footer({ post, light = false, onCheer, onMenu }: { post: FeedPost; light?: boolean } & Omit<Props, "post">) {
  const { t } = useI18n();
  return (
    <View style={styles.footer}>
      <Pressable
        onPress={onCheer}
        hitSlop={8}
        accessibilityRole="button"
        accessibilityState={{ selected: post.cheered }}
        accessibilityLabel={t("cheerA11y", { n: post.cheers })}
        style={({ pressed }) => [
          styles.cheer,
          light ? styles.cheerLight : styles.cheerDark,
          post.cheered && (light ? styles.cheerOnLight : styles.cheerOn),
          pressed && styles.pressed,
        ]}
      >
        <Text style={styles.cheerEmoji}>👏</Text>
        <Text style={[styles.cheerCount, light ? styles.light : post.cheered ? styles.cheerCountOn : null]}>
          {post.cheers}
        </Text>
      </Pressable>
      <Pressable onPress={onMenu} hitSlop={10} accessibilityRole="button" accessibilityLabel={t("postOptions")} style={styles.menu}>
        <Text style={[styles.menuDots, light ? styles.light : null]}>⋯</Text>
      </Pressable>
    </View>
  );
}

const styles = StyleSheet.create({
  flex: { flex: 1, gap: 2 },
  row: { flexDirection: "row", alignItems: "center", gap: 12 },
  achievement: { borderRadius: 20, padding: 16, overflow: "hidden" },
  bubble: {
    position: "absolute",
    width: 140,
    height: 140,
    borderRadius: 70,
    top: -50,
    right: -40,
    backgroundColor: "rgba(255,255,255,0.15)",
  },
  medal: {
    width: 58,
    height: 58,
    borderRadius: 29,
    backgroundColor: "rgba(255,255,255,0.25)",
    alignItems: "center",
    justifyContent: "center",
  },
  medalEmoji: { fontSize: 30, lineHeight: 36 },
  light: { color: "#FFFFFF" },
  lightSoft: { color: "rgba(255,255,255,0.85)" },
  story: {
    borderRadius: 20,
    padding: 16,
    gap: 10,
    backgroundColor: colors.white,
    borderWidth: 1,
    borderColor: colors.rule,
    borderLeftWidth: 6,
  },
  tag: { width: 36, height: 36, borderRadius: 18, backgroundColor: colors.paperDeep, alignItems: "center", justifyContent: "center" },
  tagEmoji: { fontSize: 18 },
  storyText: { fontFamily: fonts.hand, fontSize: 19, lineHeight: 28, color: colors.ink },
  footer: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", marginTop: 8 },
  cheer: { flexDirection: "row", alignItems: "center", gap: 6, paddingVertical: 6, paddingHorizontal: 12, borderRadius: 18 },
  cheerDark: { backgroundColor: colors.paperDeep },
  cheerLight: { backgroundColor: "rgba(255,255,255,0.2)" },
  cheerOn: { backgroundColor: colors.highlight },
  cheerOnLight: { backgroundColor: "rgba(255,255,255,0.4)" },
  cheerEmoji: { fontSize: 16 },
  cheerCount: { fontFamily: fonts.bodyBold, fontSize: 14, color: colors.ink },
  cheerCountOn: { color: colors.ink },
  pressed: { opacity: 0.7 },
  menu: { paddingHorizontal: 8, paddingVertical: 2 },
  menuDots: { fontSize: 24, lineHeight: 26, color: colors.pencil },
});
