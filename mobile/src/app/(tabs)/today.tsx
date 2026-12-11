import * as Haptics from "expo-haptics";
import { router, useFocusEffect } from "expo-router";
import { useCallback, useEffect, useRef, useState } from "react";
import { ActivityIndicator, Alert, Pressable, RefreshControl, ScrollView, StyleSheet, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { useI18n } from "../../i18n";
import { api, messageOf } from "../../lib/api";
import { useAuth } from "../../lib/auth";
import { diaryDate } from "../../lib/time";
import type { CompleteResult, LeagueResponse, Mission, Plan, Task } from "../../lib/types";
import { Button } from "../../ui/Button";
import { ProgressBar } from "../../ui/ProgressBar";
import { TaskRow } from "../../ui/TaskRow";
import { HeroCard, HeroChip } from "../../ui/HeroCard";
import { personaGradient } from "../../ui/gradients";
import { colors, MARGIN_X, tierMedal } from "../../ui/theme";
import { Txt } from "../../ui/Txt";
import { useToast } from "../../ui/useToast";
import { getItem, setItem } from "../../lib/storage";

type ReportTarget = { kind: "coach"; plan_id: number } | { kind: "task"; task_id: number };

type RankInfo = { rank: number; size: number; tier: number; tierName: string };

function rankFrom(league: LeagueResponse | null): RankInfo | null {
  if (!league || league.solo || !league.league || !league.members) return null;
  const me = league.members.find((row) => row.is_me);
  if (!me) return null;
  return { rank: me.rank, size: league.members.length, tier: league.league.tier, tierName: league.league.tier_name };
}

export default function TodayScreen() {
  const { t, lang } = useI18n();
  const { profile, setProfile } = useAuth();
  const [rank, setRank] = useState<RankInfo | null>(null);
  const [mission, setMission] = useState<Mission | null>(null);
  const [passed, setPassed] = useState<{ name: string; rank: number } | null>(null);
  const [plan, setPlan] = useState<Plan | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const [busyTask, setBusyTask] = useState<number | null>(null);
  const [expanded, setExpanded] = useState<number | null>(null);
  const [regenerating, setRegenerating] = useState(false);
  const [now, setNow] = useState(() => Date.now());
  const loadedOnce = useRef(false);
  const toast = useToast();
  const showToast = toast.show;

  useEffect(() => {
    if (passed) showToast(t("overtaken", { name: passed.name, rank: passed.rank }));
  }, [passed, showToast, t]);

  const load = useCallback(async () => {
    setError(null);
    try {
      const [fresh, me, league, goal] = await Promise.all([
        api.todayPlan(),
        api.me(),
        api.league().catch(() => null),
        api.mission().catch(() => ({ mission: null })),
      ]);
      setPlan(fresh);
      setProfile(me);
      setRank(rankFrom(league));
      setMission(goal.mission);
      setPassed(await overtakeCheck(league));
    } catch (err) {
      setError(messageOf(err));
    } finally {
      loadedOnce.current = true;
      setNow(Date.now());
    }
  }, [setProfile]);

  useFocusEffect(
    useCallback(() => {
      void load();
    }, [load]),
  );

  // Bhasha ya role model badalne par server naya plan bana deta hai, isliye dobara load.
  const profileLanguage = profile?.language;
  const personaSlug = profile?.persona?.slug;
  useEffect(() => {
    if (loadedOnce.current) void load();
  }, [lang, profileLanguage, personaSlug, load]);

  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now()), 60_000);
    return () => clearInterval(timer);
  }, []);

  async function refresh() {
    setRefreshing(true);
    await load();
    setRefreshing(false);
  }

  function celebrate(result: CompleteResult) {
    const lines: string[] = [];
    if (result.level_up) lines.push(t("levelUp", { level: result.level.name }));
    for (const badge of result.new_badges) lines.push(t("newBadge", { emoji: badge.emoji, name: badge.name }));
    if (lines.length) Alert.alert(t("bravo"), lines.join("\n"));
  }

  async function complete(task: Task) {
    setBusyTask(task.id);
    try {
      const result = await api.completeTask(task.id);
      Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success).catch(() => undefined);
      toast.show(result.comeback ? `${t("welcomeBack")} ${result.message}` : result.message);
      celebrate(result);
      await load();
    } catch (err) {
      toast.show(messageOf(err));
    } finally {
      setBusyTask(null);
    }
  }

  async function undo(task: Task) {
    setBusyTask(task.id);
    try {
      const result = await api.undoTask(task.id);
      toast.show(result.message);
      await load();
    } catch (err) {
      toast.show(messageOf(err));
    } finally {
      setBusyTask(null);
    }
  }

  function toggle(task: Task) {
    if (busyTask !== null) return;
    if (task.status === "done") {
      Alert.alert(t("undoTitle"), t("undoBody"), [
        { text: t("keepIt"), style: "cancel" },
        { text: t("undoYes"), style: "destructive", onPress: () => void undo(task) },
      ]);
      return;
    }
    void complete(task);
  }

  async function sendReport(target: ReportTarget, reason: "harmful" | "wrong") {
    try {
      const result = await api.report({ ...target, reason });
      toast.show(result.detail);
    } catch (err) {
      toast.show(messageOf(err));
    }
  }

  // Google Play ki AI policy: AI ka banaya content user report kar sake.
  function askReport(target: ReportTarget) {
    Alert.alert(t("reportTitle"), t("reportBody"), [
      { text: t("reasonHarmful"), onPress: () => void sendReport(target, "harmful") },
      { text: t("reasonWrong"), onPress: () => void sendReport(target, "wrong") },
      { text: t("cancel"), style: "cancel" },
    ]);
  }

  async function regenerate() {
    setRegenerating(true);
    try {
      setPlan(await api.regeneratePlan());
      toast.show(t("newPlanReady"));
    } catch (err) {
      toast.show(messageOf(err));
    } finally {
      setRegenerating(false);
    }
  }

  if (!plan) {
    return (
      <SafeAreaView style={styles.center}>
        {error ? (
          <>
            <Txt variant="heading">{t("planLoadFailed")}</Txt>
            <Txt style={styles.centerText}>{error}</Txt>
            <View style={styles.retry}>
              <Button label={t("retry")} onPress={() => void load()} />
            </View>
          </>
        ) : (
          <>
            <ActivityIndicator color={colors.ink} />
            <Txt variant="hand" style={styles.loadingText}>
              {t("planLoading")}
            </Txt>
          </>
        )}
      </SafeAreaView>
    );
  }

  const done = plan.tasks.filter((task) => task.status === "done").length;

  return (
    <SafeAreaView edges={["top"]} style={styles.safe}>
      <ScrollView
        contentContainerStyle={styles.scroll}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={refresh} tintColor={colors.ink} />}
      >
        <View style={styles.heroWrap}>
          <HeroCard colors={personaGradient(plan.persona?.color)} sticker={plan.persona?.emoji ?? "📒"}>
            <Txt variant="title" style={styles.heroTitle}>
              {diaryDate(plan.date, lang ?? "hinglish")}
            </Txt>
            <Txt variant="bodyMedium" style={styles.heroSoft}>
              {plan.persona?.name}, {profile?.level.name}
            </Txt>
            <View style={styles.heroChips} accessibilityLabel={t("streakA11y", { n: profile?.streak ?? 0 })}>
              <HeroChip label={`🔥 ${profile?.streak ?? 0} ${t("streakLabel")}`} />
              <HeroChip label={`⭐ ${plan.points_earned} / ${plan.daily_cap}`} />
              {mission ? (
                <HeroChip
                  label={
                    mission.days_left === 0
                      ? t("missionToday", { title: mission.title })
                      : t("missionChip", { title: mission.title, n: mission.days_left })
                  }
                />
              ) : null}
            </View>
            <Pressable
              onPress={() => router.push("/coach")}
              accessibilityRole="button"
              style={({ pressed }) => [styles.coachPill, pressed && styles.pressed]}
            >
              <Txt variant="bodyMedium" style={styles.coachPillText}>
                {t("coachOpen")}
              </Txt>
            </Pressable>
          </HeroCard>
        </View>

        {plan.coach_message ? (
          <View style={styles.remark}>
            <Txt variant="small" style={styles.remarkName}>
              {t("coachWrote", { coach: plan.persona?.coach_name ?? "Coach" })}
            </Txt>
            <Txt variant="hand">{plan.coach_message}</Txt>
            <Pressable
              onPress={() => askReport({ kind: "coach", plan_id: plan.id })}
              hitSlop={8}
              accessibilityRole="button"
              style={styles.reportLink}
            >
              <Txt variant="small" style={styles.reportText}>
                🚩 {t("report")}
              </Txt>
            </Pressable>
          </View>
        ) : null}

        <View style={styles.score}>
          <View style={styles.scoreLine}>
            <Txt variant="label">
              {t("todaysPoints", { done, total: plan.tasks.length })}
            </Txt>
            <Txt variant="marks" style={styles.scoreNumber}>
              {plan.points_earned}
              <Txt variant="small"> / {plan.daily_cap}</Txt>
            </Txt>
          </View>
          <ProgressBar value={plan.points_earned / plan.daily_cap} />
          {plan.perfect_bonus_awarded ? <Txt variant="small">{t("perfectDay")}</Txt> : null}
          {rank ? (
            <Pressable
              onPress={() => router.navigate("/league")}
              accessibilityRole="button"
              style={({ pressed }) => [styles.rankStrip, pressed && styles.pressed]}
            >
              <Txt variant="bodyMedium">
                {t("rankStrip", {
                  medal: tierMedal[rank.tier] ?? "🏅",
                  tier: rank.tierName,
                  rank: rank.rank,
                  size: rank.size,
                })}
              </Txt>
            </Pressable>
          ) : null}
        </View>

        <View style={styles.page}>
          <View style={styles.marginLine} />
          {plan.tasks.map((task) => (
            <TaskRow
              key={task.id}
              task={task}
              now={now}
              busy={busyTask === task.id}
              expanded={expanded === task.id}
              onToggle={() => toggle(task)}
              onExpand={() => setExpanded((current) => (current === task.id ? null : task.id))}
              onReport={() => askReport({ kind: "task", task_id: task.id })}
            />
          ))}
        </View>

        <Txt variant="small" style={styles.hint}>
          {t("todayHint")}
        </Txt>
        {plan.can_regenerate ? (
          <View style={styles.regenerate}>
            <Button label={t("regenerate")} kind="quiet" onPress={regenerate} loading={regenerating} />
          </View>
        ) : null}
      </ScrollView>
      {toast.node}
    </SafeAreaView>
  );
}

/** Pichhli baar se rank gira ho toh batao kisne peeche kiya (isi hafte me). */
async function overtakeCheck(league: LeagueResponse | null): Promise<{ name: string; rank: number } | null> {
  const members = league?.members ?? [];
  const me = members.find((row) => row.is_me);
  if (!league?.league || !me) return null;
  const key = "roleup.lastRank";
  const previous = await getItem(key);
  await setItem(key, `${league.league.week_start}|${me.rank}`);
  if (!previous) return null;
  const [week, rankText] = previous.split("|");
  if (week !== league.league.week_start || me.rank <= Number(rankText)) return null;
  const above = members.find((row) => row.rank === me.rank - 1);
  return above ? { name: above.username, rank: me.rank } : null;
}

const styles = StyleSheet.create({
  coachPill: {
    alignSelf: "flex-start",
    marginTop: 12,
    backgroundColor: "rgba(255,255,255,0.22)",
    borderRadius: 999,
    paddingHorizontal: 14,
    paddingVertical: 8,
  },
  coachPillText: { color: "#FFFFFF" },
  safe: { flex: 1, backgroundColor: colors.paper },
  center: { flex: 1, alignItems: "center", justifyContent: "center", padding: 32, gap: 12, backgroundColor: colors.paper },
  centerText: { textAlign: "center" },
  loadingText: { textAlign: "center", color: colors.ink },
  retry: { alignSelf: "stretch", marginTop: 8 },
  scroll: { paddingBottom: 96 },
  heroWrap: { paddingHorizontal: 16, paddingTop: 12 },
  heroTitle: { color: "#FFFFFF" },
  heroSoft: { color: "rgba(255,255,255,0.88)" },
  heroChips: { flexDirection: "row", flexWrap: "wrap", gap: 8, marginTop: 6 },
  remark: {
    marginTop: 16,
    marginLeft: MARGIN_X + 14,
    marginRight: 20,
    paddingLeft: 12,
    borderLeftWidth: 2,
    borderLeftColor: colors.margin,
  },
  remarkName: { color: colors.margin },
  reportLink: { alignSelf: "flex-start", marginTop: 4, paddingVertical: 4 },
  reportText: { color: colors.margin },
  score: { marginTop: 20, marginHorizontal: 20, gap: 6 },
  scoreLine: { flexDirection: "row", alignItems: "baseline", justifyContent: "space-between" },
  scoreNumber: { color: colors.ink },
  page: { marginTop: 18, borderTopWidth: 1, borderTopColor: colors.rule },
  marginLine: { position: "absolute", left: MARGIN_X, top: 0, bottom: 0, width: 1.5, backgroundColor: colors.margin },
  hint: { marginTop: 14, marginLeft: MARGIN_X + 14, marginRight: 20 },
  rankStrip: {
    marginTop: 8,
    paddingVertical: 10,
    paddingHorizontal: 12,
    borderRadius: 10,
    backgroundColor: colors.highlight,
  },
  pressed: { opacity: 0.75 },
  regenerate: { marginTop: 8, marginLeft: MARGIN_X + 6, alignItems: "flex-start" },
});
