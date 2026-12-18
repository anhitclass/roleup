import { LinearGradient } from "expo-linear-gradient";
import { router } from "expo-router";
import { Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { useI18n } from "../../i18n";
import type { StringKey } from "../../i18n/strings";
import { gradients, type Gradient } from "../../ui/gradients";
import { PaperBackground } from "../../ui/PaperBackground";
import { colors, fonts } from "../../ui/theme";
import { Txt } from "../../ui/Txt";

type Tile = { emoji: string; title: StringKey; sub: StringKey; route: string; colors: Gradient };

const TILES: Tile[] = [
  { emoji: "⏱️", title: "tileFocus", sub: "tileFocusSub", route: "/focus", colors: gradients.level },
  { emoji: "⚔️", title: "tileDuels", sub: "tileDuelsSub", route: "/duels", colors: gradients.fire },
  { emoji: "👥", title: "tileSquad", sub: "tileSquadSub", route: "/squad", colors: gradients.chat },
  { emoji: "🏆", title: "tileSeason", sub: "tileSeasonSub", route: "/season", colors: gradients.gold },
  { emoji: "🔥", title: "tileChallenges", sub: "tileChallengesSub", route: "/challenges", colors: ["#FF7EB3", "#C2185B"] },
  { emoji: "🎓", title: "tileOrgs", sub: "tileOrgsSub", route: "/orgs", colors: ["#4FC3F7", "#1565C0"] },
  { emoji: "🧑‍🏫", title: "tileCoach", sub: "tileCoachSub", route: "/coach", colors: ["#26C6DA", "#00796B"] },
  { emoji: "🎯", title: "tileMission", sub: "tileMissionSub", route: "/mission", colors: gradients.ink },
  { emoji: "📊", title: "tileWrapped", sub: "tileWrappedSub", route: "/wrapped", colors: ["#FFB74D", "#F4511E"] },
  { emoji: "🤝", title: "tileInvite", sub: "tileInviteSub", route: "/invite", colors: ["#66BB6A", "#2E7D32"] },
  { emoji: "💬", title: "tileChat", sub: "tileChatSub", route: "/chat", colors: ["#9575CD", "#4527A0"] },
  { emoji: "🔔", title: "tileNotifications", sub: "tileNotificationsSub", route: "/notifications", colors: ["#F06292", "#AD1457"] },
];

export default function ArenaScreen() {
  const { t } = useI18n();
  return (
    <SafeAreaView edges={["top"]} style={styles.safe}>
      <PaperBackground />
      <ScrollView contentContainerStyle={styles.content}>
        <Txt variant="title" accessibilityRole="header">
          🏟️ {t("arenaTitle")}
        </Txt>
        <Txt style={styles.sub}>{t("arenaSub")}</Txt>
        <Pressable accessibilityRole="button" onPress={() => router.push("/journey")} style={{ padding: 14, backgroundColor: colors.white, borderRadius: 16, borderWidth: 1, borderColor: colors.rule, marginBottom: 8 }}>
          <Txt variant="heading">🧭 My 90-Day Journey</Txt>
          <Txt>Roadmap, skills and creator programs</Txt>
        </Pressable>
        <View style={styles.grid}>
          {TILES.map((tile) => (
            <Pressable
              key={tile.route}
              onPress={() => router.push(tile.route)}
              accessibilityRole="button"
              accessibilityLabel={`${t(tile.title)}. ${t(tile.sub)}`}
              style={({ pressed }) => [styles.tileWrap, pressed && styles.pressed]}
            >
              <LinearGradient colors={tile.colors} start={{ x: 0, y: 0 }} end={{ x: 1, y: 1 }} style={styles.tile}>
                <View style={styles.bubble} />
                <Text style={styles.emoji}>{tile.emoji}</Text>
                <Text style={styles.title}>{t(tile.title)}</Text>
                <Text style={styles.tileSub}>{t(tile.sub)}</Text>
              </LinearGradient>
            </Pressable>
          ))}
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: colors.paper },
  content: { padding: 16, paddingBottom: 40, gap: 6 },
  sub: { marginBottom: 10 },
  grid: { flexDirection: "row", flexWrap: "wrap", justifyContent: "space-between", rowGap: 12 },
  tileWrap: { width: "48.5%", borderRadius: 22, overflow: "hidden" },
  pressed: { opacity: 0.85, transform: [{ scale: 0.98 }] },
  tile: { minHeight: 150, padding: 14, gap: 4, overflow: "hidden" },
  bubble: { position: "absolute", width: 120, height: 120, borderRadius: 60, right: -40, top: -40, backgroundColor: "rgba(255,255,255,0.14)" },
  emoji: { fontSize: 34 },
  title: { color: "#FFFFFF", fontFamily: fonts.bodyBold, fontSize: 17, marginTop: 6 },
  tileSub: { color: "rgba(255,255,255,0.9)", fontFamily: fonts.body, fontSize: 13, lineHeight: 17 },
});
