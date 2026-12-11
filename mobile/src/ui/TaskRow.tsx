import { ActivityIndicator, Pressable, StyleSheet, Text, View } from "react-native";

import { useI18n, type StringKey } from "../i18n";
import { clockFromIso, splitClock } from "../lib/time";
import type { Pillar, Task } from "../lib/types";
import { colors, fonts, MARGIN_X } from "./theme";
import { Txt } from "./Txt";

const PILLAR_KEY: Record<Pillar, StringKey> = {
  body: "pillarBody",
  mind: "pillarMind",
  skill: "pillarSkill",
  discipline: "pillarDiscipline",
};

type Props = {
  task: Task;
  now: number;
  busy: boolean;
  expanded: boolean;
  onToggle: () => void;
  onExpand: () => void;
  onReport?: () => void;
};

/** Diary ki ek line: margin me time, beech me task, right me tick ka gola. */
export function TaskRow({ task, now, busy, expanded, onToggle, onExpand, onReport }: Props) {
  const { t } = useI18n();
  const done = task.status === "done";
  const locked = !done && now < Date.parse(task.opens_at);
  const late = !done && now > Date.parse(task.late_after);
  const { clock, period } = splitClock(task.time);

  return (
    <View style={styles.row}>
      <View style={styles.timeCol}>
        <Text style={styles.clock}>{clock}</Text>
        <Text style={styles.period}>{period}</Text>
      </View>

      <Pressable style={styles.body} onPress={onExpand} accessibilityRole="button" accessibilityHint={t("whyHint")}>
        <Txt variant="bodyMedium" style={done ? styles.doneTitle : undefined}>
          {task.title}
        </Txt>
        <Txt variant="small">
          {t("taskMeta", { pillar: t(PILLAR_KEY[task.pillar]), min: task.duration_min, points: task.points })}
        </Txt>
        {expanded && task.why ? <Txt variant="hand" style={styles.why}>{task.why}</Txt> : null}
        {expanded && onReport ? (
          <Pressable onPress={onReport} hitSlop={8} accessibilityRole="button" style={styles.report}>
            <Txt variant="small" style={styles.reportText}>
              🚩 {t("report")}
            </Txt>
          </Pressable>
        ) : null}
        {locked ? <Txt variant="small">{t("opensAt", { time: clockFromIso(task.opens_at) })}</Txt> : null}
        {late ? <Txt variant="small" style={styles.late}>{t("lateNow")}</Txt> : null}
        {done && task.was_late ? <Txt variant="small" style={styles.late}>{t("wasLate")}</Txt> : null}
      </Pressable>

      <Pressable
        onPress={onToggle}
        disabled={locked || busy}
        hitSlop={10}
        accessibilityRole="checkbox"
        accessibilityLabel={task.title}
        accessibilityState={{ checked: done, disabled: locked || busy, busy }}
        style={styles.tickArea}
      >
        {busy ? (
          <ActivityIndicator color={colors.ink} />
        ) : done ? (
          <View style={styles.doneMark}>
            <Text style={styles.tick}>✓</Text>
            <Text style={styles.marks}>+{task.awarded_points}</Text>
          </View>
        ) : (
          <View style={[styles.circle, locked && styles.circleLocked]} />
        )}
      </Pressable>
    </View>
  );
}

const styles = StyleSheet.create({
  row: {
    flexDirection: "row",
    alignItems: "flex-start",
    minHeight: 76,
    paddingVertical: 12,
    paddingRight: 16,
    borderBottomWidth: 1,
    borderBottomColor: colors.rule,
  },
  timeCol: { width: MARGIN_X, alignItems: "center", paddingTop: 2 },
  clock: { fontFamily: fonts.hand, fontSize: 17, lineHeight: 22, color: colors.pencil },
  period: { fontFamily: fonts.body, fontSize: 11, color: colors.pencil },
  body: { flex: 1, paddingLeft: 14, paddingRight: 8, gap: 2 },
  doneTitle: { color: colors.pencil, textDecorationLine: "line-through" },
  why: { marginTop: 4 },
  report: { alignSelf: "flex-start", marginTop: 4, paddingVertical: 4 },
  reportText: { color: colors.margin },
  late: { color: colors.margin },
  tickArea: { width: 56, minHeight: 44, alignItems: "center", justifyContent: "center" },
  circle: { width: 30, height: 30, borderRadius: 15, borderWidth: 2, borderColor: colors.ink, backgroundColor: colors.white },
  circleLocked: { opacity: 0.3 },
  doneMark: { alignItems: "center" },
  tick: { fontFamily: fonts.handBold, fontSize: 30, lineHeight: 32, color: colors.tick },
  marks: { fontFamily: fonts.handBold, fontSize: 15, lineHeight: 18, color: colors.tick },
});
