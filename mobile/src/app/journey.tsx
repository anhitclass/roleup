import { router, useFocusEffect } from "expo-router";
import { useCallback, useState } from "react";
import { ActivityIndicator, Alert, StyleSheet, TextInput, View } from "react-native";
import { journeyApi, type Journey, type JourneyState, type Stage } from "../lib/journey";
import { messageOf } from "../lib/api";
import { Button } from "../ui/Button";
import { HeroCard } from "../ui/HeroCard";
import { gradients } from "../ui/gradients";
import { StackScreen } from "../ui/StackScreen";
import { colors, fonts } from "../ui/theme";
import { Txt } from "../ui/Txt";

export default function JourneyScreen() {
  const [state, setState] = useState<JourneyState | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [editing, setEditing] = useState<number | null>(null);
  const [note, setNote] = useState("");
  const load = useCallback(async () => {
    setRefreshing(true); setError(null);
    try { setState(await journeyApi.current()); }
    catch (err) { setError(messageOf(err)); }
    finally { setRefreshing(false); }
  }, []);
  useFocusEffect(useCallback(() => { void load(); }, [load]));
  const journey = state?.journey;
  function update(next: Journey) {
    setState(prev => prev ? { ...prev, journey: next } : prev);
    setEditing(null); setNote("");
  }
  async function start(replace: boolean) {
    setBusy(true); setError(null);
    try { await journeyApi.start(replace); setEditing(null); setNote(""); await load(); }
    catch (err) { setError(messageOf(err)); }
    finally { setBusy(false); }
  }
  function confirmStart() {
    if (journey) Alert.alert("Start a new journey?", "Your current journey will be archived and a new 90-day window will begin.", [
      { text: "Cancel", style: "cancel" }, { text: "Start new", onPress: () => void start(true) },
    ]);
    else void start(false);
  }
  async function save(stage: Stage, remove = false) {
    if (!journey) return;
    setBusy(true); setError(null);
    try { update(await (remove ? journeyApi.removeOutcome(journey.id, stage.index) : journeyApi.outcome(journey.id, stage.index, note.trim()))); }
    catch (err) { setError(messageOf(err)); }
    finally { setBusy(false); }
  }
  const percent = journey ? Math.round(journey.milestones_completed / journey.stages.length * 100) : 0;
  return (
    <StackScreen title="My Journey" emoji="🧭" refreshing={refreshing} onRefresh={() => { if (!busy) void load(); }}>
      {error ? <View style={styles.card}><Txt style={styles.error}>{error}</Txt><Button label="Retry" kind="outline" onPress={() => void load()} disabled={busy} /></View> : null}
      {!state && !error ? <ActivityIndicator color={colors.ink} /> : null}
      {state && !journey ? <View style={styles.card}>
        <Txt variant="heading">Become who you want to be.</Txt>
        <Txt>Build your {state.persona ?? "chosen role"} skills through four structured stages over 90 days.</Txt>
        <Button label="Start my 90-day journey" onPress={confirmStart} loading={busy} disabled={!state.persona} />
      </View> : null}
      {journey ? <>
        <HeroCard colors={gradients.ink} sticker="🧭">
          <Txt variant="heading" style={styles.white}>{journey.title}</Txt>
          <Txt style={styles.white}>{journey.window_complete ? "90-day window complete" : `Day ${journey.day} of 90`}</Txt>
          <Txt style={styles.white}>{journey.milestones_completed} of {journey.stages.length} milestones recorded · {percent}%</Txt>
          <View style={styles.track}><View style={[styles.fill, { width: `${percent}%` }]} /></View>
        </HeroCard>
        {!state?.persona_matches ? <View style={styles.card}><Txt>Your role model changed. This journey is saved, but it will no longer guide daily plans until you return to that role or start a new journey.</Txt></View> : null}
        <Txt variant="heading">Transformation roadmap</Txt>
        {journey.stages.map(stage => <View key={stage.index} style={styles.card}>
          <Txt variant="bodyMedium" style={styles.muted}>DAYS {stage.start}–{stage.end} · {stage.note ? "RECORDED" : stage.unlocked ? "UNLOCKED" : "LOCKED"}</Txt>
          <Txt variant="heading">{stage.title}</Txt>
          <Txt>{stage.objective}</Txt>
          <Txt style={styles.muted}>Skill: {stage.skill}</Txt>
          {stage.note ? <View style={styles.note}><Txt>{stage.note}</Txt><Txt style={styles.muted}>Private, self-reported outcome</Txt></View> : null}
          {stage.unlocked && editing === stage.index ? <>
            <TextInput style={styles.input} value={note} onChangeText={setNote} placeholder="What did you achieve? Record a result, comparison or observation." placeholderTextColor={colors.pencil} multiline maxLength={500} editable={!busy} />
            <Txt style={styles.muted}>{note.length}/500 · Do not include private information about other people.</Txt>
            <Button label="Save outcome" onPress={() => void save(stage)} loading={busy} disabled={note.trim().length < 10} />
            <Button label="Cancel" kind="quiet" onPress={() => { setEditing(null); setNote(""); }} disabled={busy} />
          </> : stage.unlocked ? <>
            <Button label={stage.note ? "Edit outcome" : "Record milestone outcome"} kind="outline" disabled={busy} onPress={() => { setEditing(stage.index); setNote(stage.note ?? ""); }} />
            {stage.note ? <Button label="Remove outcome" kind="danger" disabled={busy} onPress={() => Alert.alert("Remove outcome?", "This removes the recorded milestone.", [{ text: "Cancel", style: "cancel" }, { text: "Remove", style: "destructive", onPress: () => void save(stage, true) }])} /> : null}
          </> : null}
        </View>)}
        <Txt variant="heading">Skill progression</Txt>
        <View style={styles.card}>
          <Txt style={styles.muted}>Milestone results are self-reported, not verified skill ratings.</Txt>
          {journey.stages.map(stage => <View key={stage.index} style={styles.skillRow}><Txt variant="bodyMedium">{stage.skill}</Txt><Txt style={stage.note ? styles.done : styles.muted}>{stage.note ? "Outcome recorded" : "Not yet recorded"}</Txt></View>)}
        </View>
        <Txt variant="heading">Practice activity</Txt>
        <View style={styles.card}>
          <Txt style={styles.muted}>Completed tasks and planned minutes since this journey started. Activity is not proof of mastery.</Txt>
          {journey.practice.map(p => <View key={p.pillar} style={styles.skillRow}><Txt variant="bodyMedium" style={{ textTransform: "capitalize" }}>{p.pillar}</Txt><Txt>{p.completed} tasks · {p.minutes} min</Txt></View>)}
        </View>
        <Button label="Start a different personal journey" kind="outline" disabled={busy || !state?.persona} onPress={confirmStart} />
      </> : null}
      <Button label="Explore creator programs" kind="outline" disabled={busy} onPress={() => router.push("/programs")} />
      <Txt style={styles.muted}>New journeys guide newly generated daily plans. Existing tasks and XP are preserved.</Txt>
    </StackScreen>
  );
}
const styles = StyleSheet.create({
  card: { backgroundColor: colors.white, borderWidth: 1, borderColor: colors.rule, borderRadius: 18, padding: 15, gap: 10 },
  white: { color: colors.white }, muted: { color: colors.pencil }, error: { color: colors.margin }, done: { color: colors.tick },
  track: { height: 9, backgroundColor: "rgba(255,255,255,0.3)", borderRadius: 8, overflow: "hidden" }, fill: { height: 9, backgroundColor: colors.highlight },
  note: { backgroundColor: colors.paper, borderRadius: 10, padding: 12, gap: 4 },
  input: { borderWidth: 1, borderColor: colors.rule, borderRadius: 12, padding: 12, minHeight: 90, textAlignVertical: "top", fontFamily: fonts.body, fontSize: 16, color: colors.ink },
  skillRow: { borderBottomWidth: StyleSheet.hairlineWidth, borderBottomColor: colors.rule, paddingVertical: 6, gap: 2 },
});
