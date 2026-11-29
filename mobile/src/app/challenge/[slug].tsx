import * as Haptics from "expo-haptics";
import { useLocalSearchParams } from "expo-router";
import { useCallback, useEffect, useState } from "react";
import { ActivityIndicator, StyleSheet, View } from "react-native";

import { useI18n } from "../../i18n";
import { api, messageOf } from "../../lib/api";
import type { ChallengeDetail } from "../../lib/types";
import { Button } from "../../ui/Button";
import { HeroCard, HeroChip } from "../../ui/HeroCard";
import { RankRow } from "../../ui/RankRow";
import { StackScreen } from "../../ui/StackScreen";
import { colors } from "../../ui/theme";
import { Txt } from "../../ui/Txt";
import { useToast } from "../../ui/useToast";

const COLORS = ["#FF7EB3", "#C2185B"] as const;

export default function ChallengeScreen() {
  const { slug } = useLocalSearchParams<{ slug: string }>();
  const { t } = useI18n();
  const toast = useToast();
  const show = toast.show;
  const [data, setData] = useState<ChallengeDetail | null>(null);
  const [busy, setBusy] = useState(false);
  const [refreshing, setRefreshing] = useState(false);

  const load = useCallback(async () => {
    if (!slug) return;
    try {
      setData(await api.challenge(slug));
    } catch (err) {
      show(messageOf(err));
    }
  }, [slug, show]);

  useEffect(() => {
    void load();
  }, [load]);

  async function run(task: () => Promise<{ detail: string }>, celebrate = false) {
    setBusy(true);
    try {
      const result = await task();
      if (celebrate) Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success).catch(() => undefined);
      show(result.detail);
      await load();
    } catch (err) {
      show(messageOf(err));
    } finally {
      setBusy(false);
    }
  }

  async function refresh() {
    setRefreshing(true);
    await load();
    setRefreshing(false);
  }

  const mine = data?.my ?? null;
  const progress = data && mine ? Math.min(1, mine.check_ins / data.days) : 0;

  return (
    <StackScreen title={data?.title ?? t("tileChallenges")} emoji={data?.emoji ?? "🔥"} colors={COLORS} refreshing={refreshing} onRefresh={refresh} overlay={toast.node}>
      {!data ? (
        <ActivityIndicator color={colors.ink} />
      ) : (
        <>
          <HeroCard colors={COLORS} sticker={data.emoji}>
            <Txt variant="heading" style={styles.white}>
              {data.title}
            </Txt>
            <Txt style={styles.white}>{data.description}</Txt>
            <View style={styles.chips}>
              <HeroChip label={t("challengeTask", { task: data.task })} />
              <HeroChip label={t("challengePeople", { n: data.participants })} />
            </View>
          </HeroCard>

          {mine ? (
            <View style={styles.card}>
              <Txt variant="heading">{t("challengeProgress", { n: mine.check_ins, days: data.days })}</Txt>
              <View style={styles.track}>
                <View style={[styles.fill, { width: `${Math.round(progress * 100)}%` }]} />
              </View>
              {mine.completed ? (
                <Txt variant="bodyMedium">{t("challengeDoneLabel")}</Txt>
              ) : mine.expired ? (
                <Txt variant="bodyMedium">{t("challengeExpiredLabel")}</Txt>
              ) : (
                <>
                  <Txt variant="small">{t("challengeWindow", { n: mine.days_left })}</Txt>
                  {mine.checked_today ? (
                    <Txt variant="bodyMedium">{t("challengeChecked")}</Txt>
                  ) : (
                    <Button label={t("challengeCheckIn")} onPress={() => void run(() => api.checkIn(data.slug), true)} loading={busy} />
                  )}
                </>
              )}
            </View>
          ) : (
            <Button label={t("challengeJoin")} onPress={() => void run(() => api.joinChallenge(data.slug))} loading={busy} />
          )}

          {data.leaders.length ? (
            <View style={styles.card}>
              <Txt variant="heading">{t("challengeLeaders")}</Txt>
              {data.leaders.map((row) => (
                <RankRow
                  key={row.username}
                  rank={row.rank}
                  user={row}
                  value={row.completed ? "🎯" : t("challengeProgress", { n: row.check_ins, days: data.days })}
                  highlight={row.is_me}
                />
              ))}
            </View>
          ) : null}
        </>
      )}
    </StackScreen>
  );
}

const styles = StyleSheet.create({
  white: { color: "#FFFFFF" },
  chips: { flexDirection: "row", flexWrap: "wrap", gap: 8, marginTop: 8 },
  card: { backgroundColor: colors.white, borderRadius: 18, padding: 14, gap: 8, borderWidth: 1, borderColor: colors.rule },
  track: { height: 12, borderRadius: 6, backgroundColor: colors.rule, overflow: "hidden" },
  fill: { height: 12, borderRadius: 6, backgroundColor: "#C2185B" },
});
