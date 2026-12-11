import { useCallback, useEffect, useState } from "react";
import { ActivityIndicator, Alert, Share, StyleSheet, TextInput, View } from "react-native";

import { useI18n } from "../i18n";
import { api, messageOf } from "../lib/api";
import type { Squad, SquadBoardRow } from "../lib/types";
import { Button } from "../ui/Button";
import { HeroCard, HeroChip } from "../ui/HeroCard";
import { gradients } from "../ui/gradients";
import { RankRow } from "../ui/RankRow";
import { StackScreen } from "../ui/StackScreen";
import { colors, fonts } from "../ui/theme";
import { Txt } from "../ui/Txt";
import { useToast } from "../ui/useToast";

export default function SquadScreen() {
  const { t } = useI18n();
  const toast = useToast();
  const show = toast.show;
  const [squad, setSquad] = useState<Squad | null | undefined>(undefined);
  const [board, setBoard] = useState<SquadBoardRow[]>([]);
  const [name, setName] = useState("");
  const [code, setCode] = useState("");
  const [busy, setBusy] = useState(false);
  const [refreshing, setRefreshing] = useState(false);

  const load = useCallback(async () => {
    try {
      const [mine, top] = await Promise.all([api.squad(), api.squadBoard()]);
      setSquad(mine.squad);
      setBoard(top);
    } catch (err) {
      show(messageOf(err));
    }
  }, [show]);

  useEffect(() => {
    void load();
  }, [load]);

  async function run(task: () => Promise<string | void>) {
    setBusy(true);
    try {
      const message = await task();
      if (message) show(message);
      await load();
    } catch (err) {
      show(messageOf(err));
    } finally {
      setBusy(false);
    }
  }

  function leave() {
    Alert.alert(t("squadLeaveConfirm"), undefined, [
      { text: t("cancel"), style: "cancel" },
      { text: t("squadLeave"), style: "destructive", onPress: () => void run(async () => (await api.leaveSquad()).detail) },
    ]);
  }

  async function refresh() {
    setRefreshing(true);
    await load();
    setRefreshing(false);
  }

  return (
    <StackScreen title={t("tileSquad")} emoji="👥" colors={gradients.chat} refreshing={refreshing} onRefresh={refresh} overlay={toast.node}>
      {squad === undefined ? (
        <ActivityIndicator color={colors.ink} />
      ) : squad === null ? (
        <>
          <Txt>{t("squadIntro")}</Txt>
          <View style={styles.card}>
            <TextInput value={name} onChangeText={setName} placeholder={t("squadNamePh")} placeholderTextColor={colors.pencil} maxLength={30} style={styles.input} />
            <Button label={t("squadCreate")} onPress={() => void run(async () => { await api.createSquad(name.trim()); })} loading={busy} disabled={name.trim().length < 3} />
            <Txt variant="small" style={styles.center}>
              {t("squadOr")}
            </Txt>
            <TextInput
              value={code}
              onChangeText={(value) => setCode(value.toUpperCase())}
              placeholder={t("squadCodePh")}
              placeholderTextColor={colors.pencil}
              autoCapitalize="characters"
              maxLength={8}
              style={styles.input}
            />
            <Button label={t("squadJoin")} kind="outline" onPress={() => void run(async () => (await api.joinSquad(code.trim())).detail)} disabled={code.trim().length < 4} />
          </View>
        </>
      ) : (
        <>
          <HeroCard colors={gradients.chat} sticker="👥">
            <Txt variant="title" style={styles.white}>
              {squad.name}
            </Txt>
            <View style={styles.chips}>
              <HeroChip label={t("squadStreak", { n: squad.streak })} />
              <HeroChip label={t("squadWeek", { n: squad.week_points })} />
              {squad.rank ? <HeroChip label={t("squadRank", { rank: squad.rank, total: squad.squad_count })} /> : null}
            </View>
          </HeroCard>
          <View style={styles.codeRow}>
            <Txt variant="bodyMedium" style={styles.flex} selectable>
              {t("squadCode", { code: squad.code })}
            </Txt>
            <Button label={t("squadShare")} kind="outline" onPress={() => void Share.share({ message: t("squadShareText", { name: squad.name, code: squad.code }) })} />
          </View>
          <View style={styles.card}>
            <Txt variant="heading">{t("squadMembers", { n: squad.members.length, max: squad.max_members })}</Txt>
            {squad.members.map((member) => (
              <RankRow
                key={member.username}
                user={member}
                sub={t("squadToday", { done: member.today_done, total: member.today_total })}
                value={t("pointsShort", { n: member.week_points })}
                highlight={member.is_me}
              />
            ))}
          </View>
          <Button label={t("squadLeave")} kind="quiet" onPress={leave} />
        </>
      )}

      {board.length ? (
        <View style={styles.card}>
          <Txt variant="heading">{t("squadTop")}</Txt>
          {board.map((row) => (
            <RankRow
              key={`${row.rank}-${row.name}`}
              rank={row.rank}
              user={{ username: row.name, persona_emoji: "👥", persona_color: "#4527A0" }}
              sub={t("squadMembers", { n: row.members, max: 5 })}
              value={t("pointsShort", { n: row.points })}
              highlight={row.is_mine}
            />
          ))}
        </View>
      ) : null}
    </StackScreen>
  );
}

const styles = StyleSheet.create({
  card: { backgroundColor: colors.white, borderRadius: 18, padding: 14, gap: 10, borderWidth: 1, borderColor: colors.rule },
  input: {
    backgroundColor: colors.paper,
    borderRadius: 14,
    borderWidth: 1,
    borderColor: colors.rule,
    paddingHorizontal: 14,
    paddingVertical: 12,
    fontFamily: fonts.body,
    fontSize: 16,
    color: colors.ink,
  },
  center: { textAlign: "center" },
  white: { color: "#FFFFFF" },
  chips: { flexDirection: "row", flexWrap: "wrap", gap: 8, marginTop: 8 },
  codeRow: { flexDirection: "row", alignItems: "center", gap: 10 },
  flex: { flex: 1 },
});
