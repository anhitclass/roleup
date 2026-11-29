import * as Haptics from "expo-haptics";
import { useCallback, useEffect, useRef, useState } from "react";
import { ActivityIndicator, AppState, StyleSheet, Text, View } from "react-native";

import { useI18n } from "../i18n";
import { api, messageOf } from "../lib/api";
import type { FocusSummary } from "../lib/types";
import { Button } from "../ui/Button";
import { HeroCard, HeroChip } from "../ui/HeroCard";
import { gradients } from "../ui/gradients";
import { RankRow } from "../ui/RankRow";
import { StackScreen } from "../ui/StackScreen";
import { colors, fonts } from "../ui/theme";
import { Txt } from "../ui/Txt";
import { useToast } from "../ui/useToast";

const AWAY_LIMIT_MS = 60_000;

export default function FocusScreen() {
  const { t } = useI18n();
  const toast = useToast();
  const show = toast.show;
  const [data, setData] = useState<FocusSummary | null>(null);
  const [anchor, setAnchor] = useState<number | null>(null);
  const [now, setNow] = useState(() => Date.now());
  const [busy, setBusy] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const finishing = useRef(false);
  const autoTried = useRef<number | null>(null);
  const leftAt = useRef<number | null>(null);

  const load = useCallback(async () => {
    try {
      const next = await api.focus();
      setData(next);
      // Server ne jitna time bataya usi se timer chalao, phone ki ghadi par bharosa nahi
      setAnchor(next.running ? Date.now() - next.running.elapsed_seconds * 1000 : null);
      setNow(Date.now());
    } catch (err) {
      show(messageOf(err));
    }
  }, [show]);

  useEffect(() => {
    void load();
  }, [load]);

  const running = data?.running ?? null;
  const total = running ? running.planned_minutes * 60 : 0;
  const remaining = running && anchor !== null ? Math.max(0, total - Math.floor((now - anchor) / 1000)) : 0;

  useEffect(() => {
    if (!running) return undefined;
    const id = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(id);
  }, [running]);

  const finish = useCallback(
    async (gaveUp: boolean, note?: string) => {
      if (!running || finishing.current) return;
      finishing.current = true;
      try {
        const result = await api.focusFinish(running.id, gaveUp);
        if (result.status === "completed") {
          Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success).catch(() => undefined);
        }
        show(note ?? result.detail);
      } catch (err) {
        show(messageOf(err));
      } finally {
        finishing.current = false;
        await load();
      }
    },
    [running, load, show],
  );

  useEffect(() => {
    if (running && anchor !== null && remaining === 0 && autoTried.current !== running.id) {
      autoTried.current = running.id;
      void finish(false);
    }
  }, [running, anchor, remaining, finish]);

  // App se 1 minute se zyada bahar rahe toh session toot jata hai
  useEffect(() => {
    if (!running) return undefined;
    const subscription = AppState.addEventListener("change", (state) => {
      if (state === "background") {
        leftAt.current = Date.now();
      } else if (state === "active") {
        const away = leftAt.current ? Date.now() - leftAt.current : 0;
        leftAt.current = null;
        setNow(Date.now());
        if (away > AWAY_LIMIT_MS) void finish(true, t("focusBroken"));
      }
    });
    return () => subscription.remove();
  }, [running, finish, t]);

  async function start(minutes: number) {
    setBusy(true);
    try {
      await api.focusStart(minutes);
      Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Medium).catch(() => undefined);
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

  if (!data) {
    return (
      <StackScreen title={t("tileFocus")} emoji="⏱️" colors={gradients.level} overlay={toast.node}>
        <ActivityIndicator color={colors.ink} />
      </StackScreen>
    );
  }

  const minutes = String(Math.floor(remaining / 60)).padStart(2, "0");
  const seconds = String(remaining % 60).padStart(2, "0");
  const progress = total ? 1 - remaining / total : 0;
  const quiet = data.board.every((row) => row.minutes === 0);

  return (
    <StackScreen title={t("tileFocus")} emoji="⏱️" colors={gradients.level} refreshing={refreshing} onRefresh={refresh} overlay={toast.node}>
      <HeroCard colors={gradients.level} sticker="⏱️">
        {running ? (
          <>
            <Text style={styles.timer} accessibilityLabel={`${minutes}:${seconds}`}>
              {minutes}:{seconds}
            </Text>
            <View style={styles.track}>
              <View style={[styles.fillBar, { width: `${Math.round(progress * 100)}%` }]} />
            </View>
            <Txt style={styles.white}>{t("focusRunning")}</Txt>
          </>
        ) : (
          <Txt style={styles.white}>{t("focusIntro")}</Txt>
        )}
        <View style={styles.chips}>
          <HeroChip label={t("focusToday", { n: data.today_minutes, p: data.today_points, cap: data.daily_point_cap })} />
          <HeroChip label={t("focusWeek", { n: data.week_minutes })} />
        </View>
      </HeroCard>

      {running ? (
        <Button label={t("focusGiveUp")} kind="outline" onPress={() => void finish(true)} />
      ) : (
        <View style={styles.choices}>
          {data.choices.map((choice) => (
            <View key={choice} style={styles.flex}>
              <Button label={t("focusStart", { n: choice })} onPress={() => void start(choice)} loading={busy} />
            </View>
          ))}
        </View>
      )}
      <Txt variant="small" style={styles.center}>
        {t("focusRule", { cap: data.daily_point_cap })}
      </Txt>

      <View style={styles.card}>
        <Txt variant="heading">{t("focusBoard")}</Txt>
        {quiet ? (
          <Txt variant="small">{t("focusEmpty")}</Txt>
        ) : (
          data.board.map((row) => (
            <RankRow key={row.username} rank={row.rank} user={row} value={t("minutesShort", { n: row.minutes })} highlight={row.is_me} />
          ))
        )}
      </View>
    </StackScreen>
  );
}

const styles = StyleSheet.create({
  timer: { color: "#FFFFFF", fontFamily: fonts.bodyBold, fontSize: 64, letterSpacing: 2 },
  track: { height: 10, borderRadius: 5, backgroundColor: "rgba(255,255,255,0.25)", overflow: "hidden", marginVertical: 8 },
  fillBar: { height: 10, borderRadius: 5, backgroundColor: "#FFFFFF" },
  white: { color: "#FFFFFF" },
  chips: { flexDirection: "row", flexWrap: "wrap", gap: 8, marginTop: 10 },
  choices: { flexDirection: "row", gap: 10 },
  flex: { flex: 1 },
  center: { textAlign: "center" },
  card: { backgroundColor: colors.white, borderRadius: 18, padding: 14, gap: 6, borderWidth: 1, borderColor: colors.rule },
});
