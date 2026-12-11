import { router, useFocusEffect } from "expo-router";
import { useCallback, useState } from "react";
import { ActivityIndicator, Alert, StyleSheet, TextInput, View } from "react-native";
import { journeyApi, type Program } from "../lib/journey";
import { messageOf } from "../lib/api";
import { Button } from "../ui/Button";
import { StackScreen } from "../ui/StackScreen";
import { colors, fonts } from "../ui/theme";
import { Txt } from "../ui/Txt";

const phases = ["Foundation (Days 1–15)", "Skill Development (Days 16–30)", "Execution (Days 31–60)", "Real-world Results (Days 61–90)"];
export default function ProgramsScreen() {
  const [data, setData] = useState<{ programs: Program[]; mine: Program[] } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const [busy, setBusy] = useState(false);
  const [create, setCreate] = useState(false);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [objectives, setObjectives] = useState(["", "", "", ""]);
  const load = useCallback(async () => {
    setError(null); setRefreshing(true);
    try { setData(await journeyApi.programs()); }
    catch (err) { setError(messageOf(err)); }
    finally { setRefreshing(false); }
  }, []);
  useFocusEffect(useCallback(() => { void load(); }, [load]));
  async function enroll(program: Program, replace: boolean) {
    setBusy(true); setError(null);
    try { await journeyApi.start(replace, program.id); router.replace("/journey"); }
    catch (err) { setError(messageOf(err)); }
    finally { setBusy(false); }
  }
  async function confirmEnroll(program: Program) {
    setBusy(true); setError(null);
    try {
      const state = await journeyApi.current();
      if (state.journey) Alert.alert("Replace current journey?", "Your current journey will be archived. This program begins at day 1.", [{ text: "Cancel", style: "cancel" }, { text: "Join program", onPress: () => void enroll(program, true) }]);
      else await enroll(program, false);
    } catch (err) { setError(messageOf(err)); }
    finally { setBusy(false); }
  }
  async function submit() {
    setBusy(true); setError(null);
    try {
      await journeyApi.submit(title.trim(), description.trim(), objectives.map(s => s.trim()));
      setTitle(""); setDescription(""); setObjectives(["", "", "", ""]); setCreate(false);
      await load(); Alert.alert("Submitted", "Your program is private until an administrator approves it.");
    } catch (err) { setError(messageOf(err)); }
    finally { setBusy(false); }
  }
  const valid = title.trim().length >= 3 && description.trim().length >= 10 && objectives.every(s => s.trim().length >= 10);
  return <StackScreen title="Creator Programs" emoji="🎓" refreshing={refreshing} onRefresh={() => { if (!busy) void load(); }}>
    <Txt>Explore free, reviewed 90-day programs for your current role. Your daily planner adapts them to your schedule and ability.</Txt>
    {error ? <View style={styles.card}><Txt style={styles.error}>{error}</Txt><Button label="Retry" kind="outline" onPress={() => void load()} disabled={busy} /></View> : null}
    {!data && !error ? <ActivityIndicator color={colors.ink} /> : null}
    {data?.programs.length === 0 ? <View style={styles.card}><Txt variant="heading">No published programs yet</Txt><Txt>Start a personal journey or submit a program for review.</Txt></View> : null}
    {data?.programs.map(p => <View key={p.id} style={styles.card}>
      <Txt variant="heading">{p.title}</Txt><Txt style={styles.muted}>By {p.creator} · {p.persona} · Free</Txt><Txt>{p.description}</Txt>
      {p.objectives.map((objective, index) => <View key={index}><Txt variant="bodyMedium">{phases[index]}</Txt><Txt>{objective}</Txt></View>)}
      <Button label="Join 90-day program" disabled={busy} onPress={() => void confirmEnroll(p)} />
    </View>)}
    <Txt variant="heading">Your creator programs</Txt>
    {data?.mine.map(p => <View key={p.id} style={styles.card}><Txt variant="bodyMedium">{p.title}</Txt><Txt style={styles.muted}>Status: {p.status}</Txt></View>)}
    {create ? <View style={styles.card}>
      <Txt variant="heading">Submit a program</Txt><Txt>Use your own content and measurable, safe learning goals. Approved content and your username will be visible to other users.</Txt>
      <Txt variant="bodyMedium">Program title</Txt><TextInput style={styles.input} value={title} onChangeText={setTitle} maxLength={100} editable={!busy} />
      <Txt variant="bodyMedium">Description</Txt><TextInput style={[styles.input, styles.multiline]} value={description} onChangeText={setDescription} maxLength={500} multiline editable={!busy} />
      {phases.map((phase, index) => <View key={phase} style={styles.field}><Txt variant="bodyMedium">{phase}</Txt><TextInput style={[styles.input, styles.multiline]} value={objectives[index]} onChangeText={value => setObjectives(prev => prev.map((s, i) => i === index ? value : s))} maxLength={240} multiline editable={!busy} placeholder="A measurable milestone" placeholderTextColor={colors.pencil} /></View>)}
      <Button label="Submit for approval" disabled={!valid} loading={busy} onPress={() => void submit()} />
      <Button label="Cancel" kind="quiet" disabled={busy} onPress={() => setCreate(false)} />
    </View> : <Button label="Create a program" kind="outline" disabled={busy} onPress={() => setCreate(true)} />}
  </StackScreen>;
}
const styles = StyleSheet.create({
  card: { backgroundColor: colors.white, padding: 15, borderRadius: 18, gap: 10, borderColor: colors.rule, borderWidth: 1 },
  field: { gap: 5 }, muted: { color: colors.pencil }, error: { color: colors.margin },
  input: { borderWidth: 1, borderColor: colors.rule, borderRadius: 12, padding: 12, fontFamily: fonts.body, fontSize: 16, color: colors.ink, minHeight: 48 },
  multiline: { minHeight: 80, textAlignVertical: "top" },
});
