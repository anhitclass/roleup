import { useCallback, useEffect, useState } from "react";
import { ActivityIndicator, StyleSheet, View } from "react-native";

import { useI18n } from "../i18n";
import { api, messageOf } from "../lib/api";
import type { SeasonResponse } from "../lib/types";
import { HeroCard, HeroChip } from "../ui/HeroCard";
import { gradients } from "../ui/gradients";
import { RankRow } from "../ui/RankRow";
import { StackScreen } from "../ui/StackScreen";
import { colors } from "../ui/theme";
import { Txt } from "../ui/Txt";
import { useToast } from "../ui/useToast";

export default function SeasonScreen() {
  const { t } = useI18n();
  const toast = useToast();
  const show = toast.show;
  const [data, setData] = useState<SeasonResponse | null>(null);
  const [refreshing, setRefreshing] = useState(false);

  const load = useCallback(async () => {
    try {
      setData(await api.season());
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
    <StackScreen title={t("tileSeason")} emoji="🏆" colors={gradients.gold} refreshing={refreshing} onRefresh={refresh} overlay={toast.node}>
      {!data ? (
        <ActivityIndicator color={colors.ink} />
      ) : (
        <>
          <HeroCard colors={gradients.gold} sticker="🏆">
            <Txt variant="title" style={styles.white}>
              {data.label}
            </Txt>
            <Txt style={styles.white}>
              {data.my_rank ? t("seasonMine", { points: data.my_points, rank: data.my_rank }) : t("seasonNoRank")}
            </Txt>
            <View style={styles.chips}>
              <HeroChip label={t("daysLeft", { n: data.days_left })} />
            </View>
          </HeroCard>
          <Txt variant="small">{t("seasonIntro")}</Txt>

          <View style={styles.card}>
            <Txt variant="heading">{t("seasonTop")}</Txt>
            {data.top.length === 0 ? <Txt variant="small">{t("seasonNoRank")}</Txt> : null}
            {data.top.map((row) => (
              <RankRow key={row.username} rank={row.rank} user={row} value={t("pointsShort", { n: row.points })} highlight={row.is_me} />
            ))}
          </View>

          <View style={styles.card}>
            <Txt variant="heading">🌟 {t("hallOfFame")}</Txt>
            {data.hall_of_fame.length === 0 ? <Txt variant="small">{t("hallEmpty")}</Txt> : null}
            {data.hall_of_fame.map((season) => (
              <View key={season.key} style={styles.season}>
                <Txt variant="bodyMedium">{season.label}</Txt>
                {season.winners.map((row) => (
                  <RankRow key={row.username} rank={row.rank} user={row} value={t("pointsShort", { n: row.points })} />
                ))}
              </View>
            ))}
          </View>
        </>
      )}
    </StackScreen>
  );
}

const styles = StyleSheet.create({
  white: { color: "#FFFFFF" },
  chips: { flexDirection: "row", gap: 8, marginTop: 8 },
  card: { backgroundColor: colors.white, borderRadius: 18, padding: 14, gap: 6, borderWidth: 1, borderColor: colors.rule },
  season: { gap: 2, marginTop: 6 },
});
