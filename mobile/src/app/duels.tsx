import { useCallback, useEffect, useState } from "react";
import { ActivityIndicator, Pressable, StyleSheet, Text, View } from "react-native";

import { useI18n } from "../i18n";
import { api, messageOf } from "../lib/api";
import type { ChatUser, Duel, DuelsResponse } from "../lib/types";
import { Button } from "../ui/Button";
import { HeroCard, HeroChip } from "../ui/HeroCard";
import { gradients } from "../ui/gradients";
import { RankRow } from "../ui/RankRow";
import { StackScreen } from "../ui/StackScreen";
import { colors, fonts } from "../ui/theme";
import { Txt } from "../ui/Txt";
import { useToast } from "../ui/useToast";

export default function DuelsScreen() {
  const { t } = useI18n();
  const toast = useToast();
  const show = toast.show;
  const [data, setData] = useState<DuelsResponse | null>(null);
  const [rivals, setRivals] = useState<ChatUser[]>([]);
  const [busy, setBusy] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);

  const load = useCallback(async () => {
    try {
      const [duels, league, squad] = await Promise.all([
        api.duels(),
        api.league().catch(() => null),
        api.squad().catch(() => ({ squad: null })),
      ]);
      setData(duels);
      const taken = new Set(duels.open.map((duel) => duel.other.username));
      const pool = new Map<string, ChatUser>();
      for (const row of league?.members ?? []) {
        if (!row.is_me) pool.set(row.username, row);
      }
      for (const row of squad.squad?.members ?? []) {
        if (!row.is_me) pool.set(row.username, row);
      }
      setRivals([...pool.values()].filter((user) => !taken.has(user.username)));
    } catch (err) {
      show(messageOf(err));
    }
  }, [show]);

  useEffect(() => {
    void load();
  }, [load]);

  async function challenge(user: ChatUser) {
    setBusy(user.username);
    try {
      const result = await api.createDuel(user.username);
      show(result.detail);
      await load();
    } catch (err) {
      show(messageOf(err));
    } finally {
      setBusy(null);
    }
  }

  async function act(duel: Duel, action: "accept" | "decline" | "cancel") {
    setBusy(`duel-${duel.id}`);
    try {
      const result = await api.duelAction(duel.id, action);
      show(result.detail);
      await load();
    } catch (err) {
      show(messageOf(err));
    } finally {
      setBusy(null);
    }
  }

  async function refresh() {
    setRefreshing(true);
    await load();
    setRefreshing(false);
  }

  return (
    <StackScreen title={t("tileDuels")} emoji="⚔️" colors={gradients.fire} refreshing={refreshing} onRefresh={refresh} overlay={toast.node}>
      <Txt>{t("duelsIntro")}</Txt>
      {!data ? (
        <ActivityIndicator color={colors.ink} />
      ) : (
        <>
          {data.open.length === 0 ? <Txt variant="small">{t("duelNone")}</Txt> : null}
          {data.open.map((duel) => (
            <View key={duel.id} style={styles.gap}>
              <DuelCard duel={duel} />
              {duel.status === "pending" ? (
                <View style={styles.actions}>
                  {duel.role === "incoming" ? (
                    <>
                      <View style={styles.flex}>
                        <Button label={t("duelAccept")} onPress={() => void act(duel, "accept")} loading={busy === `duel-${duel.id}`} />
                      </View>
                      <View style={styles.flex}>
                        <Button label={t("duelDecline")} kind="outline" onPress={() => void act(duel, "decline")} />
                      </View>
                    </>
                  ) : (
                    <View style={styles.flex}>
                      <Button label={t("duelCancelBtn")} kind="outline" onPress={() => void act(duel, "cancel")} />
                    </View>
                  )}
                </View>
              ) : null}
            </View>
          ))}

          <View style={styles.card}>
            <Txt variant="heading">{t("duelPick")}</Txt>
            <Txt variant="small">{t("duelPickHint")}</Txt>
            {rivals.length === 0 ? <Txt variant="small">{t("duelNoRivals")}</Txt> : null}
            {rivals.map((user) => (
              <RankRow
                key={user.username}
                user={user}
                sub={user.level_name}
                right={
                  <Pressable
                    onPress={() => void challenge(user)}
                    disabled={busy !== null}
                    hitSlop={8}
                    accessibilityRole="button"
                    accessibilityLabel={t("duelChallengeA11y", { name: user.username })}
                    style={({ pressed }) => [styles.swords, pressed && styles.pressed]}
                  >
                    {busy === user.username ? <ActivityIndicator color="#FFFFFF" /> : <Text style={styles.swordsText}>⚔️</Text>}
                  </Pressable>
                }
              />
            ))}
          </View>

          {data.recent.length ? (
            <View style={styles.gap}>
              <Txt variant="heading">{t("duelRecent")}</Txt>
              {data.recent.map((duel) => (
                <DuelCard key={duel.id} duel={duel} />
              ))}
            </View>
          ) : null}
        </>
      )}
    </StackScreen>
  );
}

function DuelCard({ duel }: { duel: Duel }) {
  const { t } = useI18n();
  const name = duel.other.username;
  const colorsFor =
    duel.status === "active"
      ? gradients.fire
      : duel.status === "pending"
        ? gradients.chat
        : duel.result === "won"
          ? gradients.gold
          : duel.result === "lost"
            ? gradients.silver
            : gradients.bronze;
  const result = duel.result === "won" ? t("duelWon") : duel.result === "lost" ? t("duelLost", { name }) : duel.result === "draw" ? t("duelDraw") : null;
  return (
    <HeroCard colors={colorsFor} sticker={duel.result === "won" ? "🏆" : "⚔️"}>
      <Txt variant="heading" style={styles.white}>
        {t("duelVs", { name })}
      </Txt>
      {duel.status === "pending" ? (
        <Txt style={styles.white}>{duel.role === "incoming" ? t("duelIncoming", { name }) : t("duelOutgoing", { name })}</Txt>
      ) : (
        <Text style={styles.score}>
          {duel.my_score} : {duel.their_score}
        </Text>
      )}
      <View style={styles.chips}>
        {duel.status === "active" && duel.days_left !== null ? <HeroChip label={t("daysLeft", { n: duel.days_left })} /> : null}
        {result ? <HeroChip label={result} /> : null}
      </View>
    </HeroCard>
  );
}

const styles = StyleSheet.create({
  gap: { gap: 10 },
  flex: { flex: 1 },
  actions: { flexDirection: "row", gap: 10 },
  white: { color: "#FFFFFF" },
  score: { color: "#FFFFFF", fontFamily: fonts.bodyBold, fontSize: 40 },
  chips: { flexDirection: "row", flexWrap: "wrap", gap: 8, marginTop: 6 },
  card: { backgroundColor: colors.white, borderRadius: 18, padding: 14, gap: 6, borderWidth: 1, borderColor: colors.rule },
  swords: { width: 42, height: 42, borderRadius: 21, alignItems: "center", justifyContent: "center", backgroundColor: "#E8414A" },
  swordsText: { fontSize: 20 },
  pressed: { opacity: 0.7 },
});
