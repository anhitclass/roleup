import { router } from "expo-router";
import { useCallback, useEffect, useState } from "react";
import { ActivityIndicator, Pressable, StyleSheet, View } from "react-native";

import { useI18n } from "../i18n";
import { api, messageOf } from "../lib/api";
import type { Challenge } from "../lib/types";
import { HeroCard, HeroChip } from "../ui/HeroCard";
import type { Gradient } from "../ui/gradients";
import { StackScreen } from "../ui/StackScreen";
import { colors } from "../ui/theme";
import { Txt } from "../ui/Txt";
import { useToast } from "../ui/useToast";

export const CHALLENGE_COLORS: Gradient[] = [
  ["#FFB74D", "#F4511E"],
  ["#4FC3F7", "#1565C0"],
  ["#81C784", "#2E7D32"],
  ["#FF7EB3", "#C2185B"],
  ["#9575CD", "#4527A0"],
];

export default function ChallengesScreen() {
  const { t } = useI18n();
  const toast = useToast();
  const show = toast.show;
  const [items, setItems] = useState<Challenge[] | null>(null);
  const [refreshing, setRefreshing] = useState(false);

  const load = useCallback(async () => {
    try {
      setItems(await api.challenges());
    } catch (err) {
      show(messageOf(err));
    }
  }, [show]);

  useEffect(() => {
    void load();
  }, [load]);

  async function refresh() {
    setRefreshing(true);
    await load();
    setRefreshing(false);
  }

  return (
    <StackScreen title={t("tileChallenges")} emoji="🔥" colors={["#FF7EB3", "#C2185B"]} refreshing={refreshing} onRefresh={refresh} overlay={toast.node}>
      <Txt>{t("challengesIntro")}</Txt>
      {!items ? <ActivityIndicator color={colors.ink} /> : null}
      {items?.map((item, index) => (
        <Pressable
          key={item.slug}
          onPress={() => router.push(`/challenge/${item.slug}`)}
          accessibilityRole="button"
          accessibilityLabel={item.title}
          style={({ pressed }) => pressed && styles.pressed}
        >
          <HeroCard colors={CHALLENGE_COLORS[index % CHALLENGE_COLORS.length]} sticker={item.emoji}>
            <Txt variant="heading" style={styles.white}>
              {item.title}
            </Txt>
            <Txt style={styles.white}>{item.description}</Txt>
            <View style={styles.chips}>
              <HeroChip label={t("challengePeople", { n: item.participants })} />
              {item.my?.completed ? (
                <HeroChip label={t("challengeDoneLabel")} />
              ) : item.my?.expired ? (
                <HeroChip label={t("challengeExpiredLabel")} />
              ) : item.my ? (
                <HeroChip label={t("challengeProgress", { n: item.my.check_ins, days: item.days })} />
              ) : null}
            </View>
          </HeroCard>
        </Pressable>
      ))}
    </StackScreen>
  );
}

const styles = StyleSheet.create({
  pressed: { opacity: 0.85 },
  white: { color: "#FFFFFF" },
  chips: { flexDirection: "row", flexWrap: "wrap", gap: 8, marginTop: 8 },
});
